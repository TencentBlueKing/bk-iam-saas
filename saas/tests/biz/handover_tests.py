# -*- coding: utf-8 -*-
"""
TencentBlueKing is pleased to support the open source community by making 蓝鲸智云-权限中心(BlueKing-IAM) available.
Copyright (C) 2017-2021 THL A29 Limited, a Tencent company. All rights reserved.
Licensed under the MIT License (the "License"); you may not use this file except in compliance with the License.
You may obtain a copy of the License at http://opensource.org/licenses/MIT
Unless required by applicable law or agreed to in writing, software distributed under the License is distributed on
an "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied. See the License for the
specific language governing permissions and limitations under the License.
"""
from datetime import timedelta
from unittest import mock

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from backend.apps.handover.constants import HandoverObjectType
from backend.apps.handover.models import HandoverRecord, HandoverTask
from backend.biz.constants import HandoverTaskStatus
from backend.biz.handover import HandoverSuppressionBiz
from backend.service.models import Subject

pytestmark = pytest.mark.django_db

GROUP = HandoverObjectType.GROUP_IDS.value
ROLE = HandoverObjectType.ROLE_IDS.value
SUCCEED = HandoverTaskStatus.SUCCEED.value
RUNNING = HandoverTaskStatus.RUNNING.value
FAILED = HandoverTaskStatus.FAILED.value


@pytest.fixture(autouse=True)
def enable_suppression(settings):
    """固定开关和窗口期，避免测试结果依赖环境变量"""
    settings.BKAPP_ENABLE_SUPPRESSION_AFTER_HANDOVER = True
    settings.BKAPP_SUPPRESSION_AFTER_HANDOVER_DAYS = 15


def create_handover(handover_from, handover_to, tasks, days_ago=0):
    """
    创建一条交接记录及其子任务

    :param tasks: [(object_type, object_id, task_status)]
    :param days_ago: 记录创建于几天前，created_time 是 auto_now_add，只能创建后再回写
    """
    record = HandoverRecord.objects.create(handover_from=handover_from, handover_to=handover_to, reason="test")
    if days_ago:
        HandoverRecord.objects.filter(id=record.id).update(created_time=timezone.now() - timedelta(days=days_ago))

    for object_type, object_id, task_status in tasks:
        HandoverTask.objects.create(
            handover_record_id=record.id,
            object_type=object_type,
            object_id=str(object_id),
            object_detail="{}",
            status=task_status,
        )
    return record


class TestFilterGroupMembers:
    biz = HandoverSuppressionBiz()

    def test_exclude_handed_over_user(self):
        create_handover("alice", "bob", [(GROUP, 1, SUCCEED)])

        result = self.biz.filter_group_members(1, Subject.from_usernames(["carol", "alice", "dave"]))

        # 过滤交接过的 alice，其余成员保持原有顺序
        assert result == Subject.from_usernames(["carol", "dave"])

    def test_keep_non_user_members(self):
        """部门等非用户成员，即使 ID 与交出人的用户名相同，也不能被过滤"""
        create_handover("10086", "bob", [(GROUP, 1, SUCCEED)])
        members = [Subject.from_username("10086"), Subject.from_department_id(10086)]

        assert self.biz.filter_group_members(1, members) == [Subject.from_department_id(10086)]

    def test_receiver_is_not_suppressed(self):
        """接收人不受影响"""
        create_handover("alice", "bob", [(GROUP, 1, SUCCEED)])
        members = Subject.from_usernames(["bob"])

        assert self.biz.filter_group_members(1, members) == members

    def test_other_group_not_affected(self):
        create_handover("alice", "bob", [(GROUP, 2, SUCCEED)])
        members = Subject.from_usernames(["alice"])

        assert self.biz.filter_group_members(1, members) == members

    def test_other_object_type_not_affected(self):
        """交接的是 ID 相同的管理员角色，不影响用户组"""
        create_handover("alice", "bob", [(ROLE, 1, SUCCEED)])
        members = Subject.from_usernames(["alice"])

        assert self.biz.filter_group_members(1, members) == members

    @pytest.mark.parametrize("task_status", [RUNNING, FAILED])
    def test_task_not_succeed_not_affected(self, task_status):
        """子任务没有交接成功，权限还在交出人手里，不能忽略"""
        create_handover("alice", "bob", [(GROUP, 1, task_status)])
        members = Subject.from_usernames(["alice"])

        assert self.biz.filter_group_members(1, members) == members

    def test_succeed_task_in_unfinished_record(self):
        """以子任务状态为准：交接记录还在执行中，但该用户组的子任务已经成功"""
        record = create_handover("alice", "bob", [(GROUP, 1, SUCCEED), (GROUP, 2, RUNNING)])
        assert record.status == "running"
        members = Subject.from_usernames(["alice"])

        assert self.biz.filter_group_members(1, members) == []
        assert self.biz.filter_group_members(2, members) == members

    @pytest.mark.parametrize("days_ago, suppressed", [(14, True), (16, False)])
    def test_after_days_window(self, days_ago, suppressed):
        create_handover("alice", "bob", [(GROUP, 1, SUCCEED)], days_ago=days_ago)
        members = Subject.from_usernames(["alice"])

        assert self.biz.filter_group_members(1, members) == ([] if suppressed else members)

    @pytest.mark.parametrize("enabled, days", [(False, 15), (True, 0), (True, -1)])
    def test_disabled_by_settings(self, settings, enabled, days):
        """开关关闭或天数不大于 0 时不过滤，也不查库"""
        settings.BKAPP_ENABLE_SUPPRESSION_AFTER_HANDOVER = enabled
        settings.BKAPP_SUPPRESSION_AFTER_HANDOVER_DAYS = days
        create_handover("alice", "bob", [(GROUP, 1, SUCCEED)])
        members = Subject.from_usernames(["alice"])

        with CaptureQueriesContext(connection) as queries:
            result = self.biz.filter_group_members(1, members)

        assert result == members
        assert len(queries) == 0

    @pytest.mark.parametrize("members", [[], [Subject.from_department_id(1)]])
    def test_no_user_members_no_query(self, members):
        with CaptureQueriesContext(connection) as queries:
            result = self.biz.filter_group_members(1, members)

        assert result == members
        assert len(queries) == 0

    def test_match_any_record_in_window(self):
        """同一用户在窗口期内有多条交接记录时，只要有一条交接过该用户组就忽略"""
        create_handover("alice", "bob", [(GROUP, 1, SUCCEED)], days_ago=10)
        create_handover("alice", "carol", [(GROUP, 2, SUCCEED)], days_ago=2)
        members = Subject.from_usernames(["alice"])

        assert self.biz.filter_group_members(1, members) == []
        assert self.biz.filter_group_members(2, members) == []

    def test_log_ignored_members(self):
        """被忽略的用户只记录在日志里，日志需要带上用户组 ID"""
        create_handover("alice", "bob", [(GROUP, 1, SUCCEED)])

        with mock.patch("backend.biz.handover.logger") as mock_logger:
            self.biz.filter_group_members(1, Subject.from_usernames(["alice", "carol"]))

        mock_logger.info.assert_called_once()
        # 日志参数依次为：模板、用户组 ID、窗口天数、被忽略的用户名
        assert mock_logger.info.call_args[0][1:] == (1, 15, "alice")

    def test_no_log_when_nothing_ignored(self):
        with mock.patch("backend.biz.handover.logger") as mock_logger:
            self.biz.filter_group_members(1, Subject.from_usernames(["alice"]))

        mock_logger.info.assert_not_called()


class TestFilterRoleManagers:
    biz = HandoverSuppressionBiz()

    def test_exclude_handed_over_user(self):
        create_handover("alice", "bob", [(ROLE, 3, SUCCEED)])

        # 过滤交接过的 alice，其余成员保持原有顺序
        assert self.biz.filter_role_managers(3, ["carol", "alice", "dave"]) == ["carol", "dave"]

    def test_other_role_not_affected(self):
        create_handover("alice", "bob", [(ROLE, 4, SUCCEED)])

        assert self.biz.filter_role_managers(3, ["alice"]) == ["alice"]

    def test_group_handover_not_affected(self):
        """交接的是 ID 相同的用户组，不影响管理员角色"""
        create_handover("alice", "bob", [(GROUP, 3, SUCCEED)])

        assert self.biz.filter_role_managers(3, ["alice"]) == ["alice"]

    def test_empty_usernames_no_query(self):
        with CaptureQueriesContext(connection) as queries:
            result = self.biz.filter_role_managers(3, [])

        assert result == []
        assert len(queries) == 0

    def test_log_ignored_managers(self):
        """被忽略的用户只记录在日志里，日志需要带上角色 ID"""
        create_handover("alice", "bob", [(ROLE, 3, SUCCEED)])

        with mock.patch("backend.biz.handover.logger") as mock_logger:
            self.biz.filter_role_managers(3, ["alice", "carol"])

        mock_logger.info.assert_called_once()
        # 日志参数依次为：模板、角色 ID、窗口天数、被忽略的用户名
        assert mock_logger.info.call_args[0][1:] == (3, 15, "alice")

    def test_no_log_when_nothing_ignored(self):
        """开放 API 会被接入系统频繁调用，没有过滤任何人时不打日志"""
        with mock.patch("backend.biz.handover.logger") as mock_logger:
            result = self.biz.filter_role_managers(3, ["alice"])

        assert result == ["alice"]
        mock_logger.info.assert_not_called()
