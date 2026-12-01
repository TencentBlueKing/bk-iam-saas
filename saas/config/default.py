from __future__ import absolute_import

"""
TencentBlueKing is pleased to support the open source community by making 蓝鲸智云 - 权限中心 (BlueKing-IAM) available.
Copyright (C) 2017-2021 THL A29 Limited, a Tencent company. All rights reserved.
Licensed under the MIT License (the "License"); you may not use this file except in compliance with the License.
You may obtain a copy of the License at http://opensource.org/licenses/MIT
Unless required by applicable law or agreed to in writing, software distributed under the License is distributed on
an "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied. See the License for the
specific language governing permissions and limitations under the License.
"""
import os
import ssl

import environ
import pymysql
from celery.schedules import crontab

from backend.util.crontab import crontab_from_string

# connect mysql
pymysql.install_as_MySQLdb()

# environ
env = environ.Env()

# Build paths inside the project like this: os.path.join(BASE_DIR, ...)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# load environment variables from .env file
environ.Env.read_env()

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = False

ALLOWED_HOSTS = ["*"]

# Application definition
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.sites",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "backend.account",
    "rest_framework",
    "django_filters",
    "drf_yasg",
    "corsheaders",
    "mptt",
    "django_prometheus",
    "django_celery_beat",
    "apigw_manager.apigw",
    "iam.contrib.iam_migration",
    "bk_notice_sdk",
    "backend.common",
    "backend.long_task",
    "backend.audit",
    "backend.debug",
    "backend.iam",
    "backend.metrics",
    "backend.apps.system",
    "backend.apps.action",
    "backend.apps.policy",
    "backend.apps.application",
    "backend.apps.resource",
    "backend.apps.approval",
    "backend.apps.group",
    "backend.apps.subject",
    "backend.apps.subject_template",
    "backend.apps.template",
    "backend.apps.organization",
    "backend.apps.role",
    "backend.apps.user",
    "backend.apps.model_builder",
    "backend.apps.handover",
    "backend.apps.mgmt",
    "backend.apps.temporary_policy",
    "backend.api.authorization",
    "backend.api.admin",
    "backend.api.management",
    "backend.api.bkci",
    "backend.api.external.staff_movement",
]

# 登录中间件
_LOGIN_MIDDLEWARE = env.str("BKAPP_LOGIN_MIDDLEWARE", default="backend.account.middlewares.LoginMiddleware")

MIDDLEWARE = [
    "backend.common.middlewares.CustomProfilerMiddleware",
    "django_prometheus.middleware.PrometheusBeforeMiddleware",
    "backend.common.middlewares.RequestProvider",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    _LOGIN_MIDDLEWARE,
    "backend.account.middlewares.TimezoneMiddleware",
    "backend.account.middlewares.RoleAuthenticationMiddleware",
    "django_prometheus.middleware.PrometheusAfterMiddleware",
    "backend.common.middlewares.LanguageMiddleware",
    "corsheaders.middleware.CorsMiddleware",
]

ROOT_URLCONF = "urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [os.path.join(BASE_DIR, "resources/templates")],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

# django 3.2 add
DEFAULT_AUTO_FIELD = "django.db.models.AutoField"

# DB router
DATABASE_ROUTERS = ["backend.audit.routers.AuditRouter"]

# Password validation
# https://docs.djangoproject.com/en/2.2/ref/settings/#auth-password-validators
AUTHENTICATION_BACKENDS = (env.str("BKAPP_AUTHENTICATION_BACKEND", default="backend.account.backends.TokenBackend"),)
AUTH_USER_MODEL = "account.User"
AUTH_PASSWORD_VALIDATORS = []

# Internationalization
# https://docs.djangoproject.com/en/2.2/topics/i18n/
LANGUAGE_CODE = "zh-hans"
LANGUAGE_COOKIE_NAME = "blueking_language"
LANGUAGE_COOKIE_PATH = "/"
TIME_ZONE = "Asia/Shanghai"
USE_I18N = True
USE_L10N = True
USE_TZ = True
LOCALE_PATHS = (os.path.join(BASE_DIR, "resources/locale"),)

# static
STATIC_VERSION = "1.0"
STATIC_ROOT = os.path.join(BASE_DIR, "staticfiles")
WHITENOISE_STATIC_PREFIX = "/staticfiles/"

# cookie
SESSION_COOKIE_NAME = "bkiam_sessionid"
SESSION_COOKIE_AGE = 60 * 60 * 24  # 1 天

# bk_language domain
BK_DOMAIN = env.str("BK_DOMAIN", default="")

# cors
CORS_ALLOW_CREDENTIALS = True  # 在 response 添加 Access-Control-Allow-Credentials, 即允许跨域使用 cookies

# rest_framework
REST_FRAMEWORK = {
    "EXCEPTION_HANDLER": "backend.common.exception_handler.exception_handler",
    "DEFAULT_PAGINATION_CLASS": "backend.common.pagination.CompatiblePagination",
    "PAGE_SIZE": 10,
    "TEST_REQUEST_DEFAULT_FORMAT": "json",
    "DEFAULT_AUTHENTICATION_CLASSES": ("rest_framework.authentication.SessionAuthentication",),
    "DEFAULT_PERMISSION_CLASSES": ("rest_framework.permissions.IsAuthenticated",),
    "DEFAULT_RENDERER_CLASSES": ("backend.common.renderers.BKAPIRenderer",),
    "DATETIME_FORMAT": "%Y-%m-%d %H:%M:%S",
    "DEFAULT_FILTER_BACKENDS": ("django_filters.rest_framework.DjangoFilterBackend",),
}

# Swagger 文档统一配置
SWAGGER_SETTINGS = {
    "DEFAULT_AUTO_SCHEMA_CLASS": "backend.common.swagger.ResponseSwaggerAutoSchema",
}

ENABLE_SWAGGER = env.bool("BKAPP_ENABLE_SWAGGER", default=False)

# CELERY 开关，使用时请改为 True，否则请保持为 False。启动方式为以下两行命令：
# worker: python manage.py celery worker -l info
# beat: python manage.py celery beat -l info
IS_USE_CELERY = True
# Broker 连接与重连。环境变量 max_retries=0 表示无限重试，避免 RabbitMQ 短暂故障后 Worker 退出。
BROKER_CONNECTION_TIMEOUT = env.int("BKAPP_CELERY_BROKER_CONNECTION_TIMEOUT", default=5)  # 单位秒
BROKER_CONNECTION_RETRY = env.bool("BKAPP_CELERY_BROKER_CONNECTION_RETRY", default=True)
broker_connection_max_retries = env.int("BKAPP_CELERY_BROKER_CONNECTION_MAX_RETRIES", default=0)
# Celery 5.1.2 会将该值直接传给 Kombu，因此需将 0 显式转为 None 才能真正无限重试。
BROKER_CONNECTION_MAX_RETRIES = broker_connection_max_retries or None
# 心跳用于及时发现已失效的 RabbitMQ 连接。
BROKER_HEARTBEAT = env.int("BKAPP_CELERY_BROKER_HEARTBEAT", default=60)
BROKER_HEARTBEAT_CHECKRATE = env.float("BKAPP_CELERY_BROKER_HEARTBEAT_CHECKRATE", default=2.0)
# 任务发布端也需要重试，但保持有限次数，避免阻塞 Web 请求过久。
CELERY_TASK_PUBLISH_RETRY = env.bool("BKAPP_CELERY_PUBLISH_RETRY", default=True)
CELERY_TASK_PUBLISH_RETRY_POLICY = {
    "max_retries": env.int("BKAPP_CELERY_PUBLISH_MAX_RETRIES", default=3),
    "interval_start": env.float("BKAPP_CELERY_PUBLISH_RETRY_INTERVAL_START", default=1.0),
    "interval_step": env.float("BKAPP_CELERY_PUBLISH_RETRY_INTERVAL_STEP", default=1.0),
    "interval_max": env.float("BKAPP_CELERY_PUBLISH_RETRY_INTERVAL_MAX", default=3.0),
}
# CELERY 并发数，默认为 2，可以通过环境变量或者 Procfile 设置
CELERYD_CONCURRENCY = env.int("BK_CELERYD_CONCURRENCY", default=2)
# 与周期任务配置的定时时区相关
CELERY_ENABLE_UTC = False
CELERY_TIMEZONE = "Asia/Shanghai"
DJANGO_CELERY_BEAT_TZ_AWARE = False
# 周期任务 beat 生产者来源
CELERYBEAT_SCHEDULER = "django_celery_beat.schedulers:DatabaseScheduler"
# Celery 队列名称
CELERY_DEFAULT_QUEUE = "bk_iam"
# close celery hijack root logger
CELERYD_HIJACK_ROOT_LOGGER = False
# disable remote control
CELERY_ENABLE_REMOTE_CONTROL = False
# Celery 消息序列化
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"
# CELERY 配置，申明任务的文件路径，即包含有 @task 装饰器的函数文件
CELERY_IMPORTS = (
    "backend.apps.organization.tasks",
    "backend.apps.role.tasks",
    "backend.apps.application.tasks",
    "backend.apps.user.tasks",
    "backend.apps.group.tasks",
    "backend.apps.action.tasks",
    "backend.apps.policy.tasks",
    "backend.audit.tasks",
    "backend.long_task.tasks",
    "backend.apps.temporary_policy.tasks",
    "backend.api.bkci.tasks",
    "backend.apps.handover.tasks",
)
ORGANIZATION_SYNC_CRONTAB = env.str("BKAPP_ORGANIZATION_SYNC_CRONTAB", default="0 0 * * *")  # 默认每天 0 时
# 是否在一个整体事务中提交组织架构同步的 DB 变更；关闭后由 Django autocommit 分批提交
ENABLE_ORGANIZATION_SYNC_TRANSACTION = env.bool("BKAPP_ENABLE_ORGANIZATION_SYNC_TRANSACTION", default=True)
_org_sync_schedule = crontab_from_string(ORGANIZATION_SYNC_CRONTAB)

CELERYBEAT_SCHEDULE = {
    "periodic_sync_organization": {
        "task": "backend.apps.organization.tasks.sync_organization",
        "schedule": _org_sync_schedule,  # 根据环境变量设置的同步周期动态调整
    },
    "periodic_clean_subject_to_delete": {
        "task": "backend.apps.organization.tasks.clean_subject_to_delete",
        "schedule": crontab(minute=0, hour=2),  # 每天凌晨 2 时执行
    },
    "periodic_sync_new_users": {
        "task": "backend.apps.organization.tasks.sync_new_users",
        "schedule": crontab(),  # 每 1 分钟执行一次
    },
    "periodic_sync_system_manager": {
        "task": "backend.apps.role.tasks.sync_system_manager",
        "schedule": crontab(minute="*/5"),  # 每 5 分钟执行一次
    },
    "periodic_check_or_update_application_status": {
        "task": "backend.apps.application.tasks.check_or_update_application_status",
        "schedule": crontab(minute="*/30"),  # 每 30 分钟执行一次
    },
    "periodic_user_expired_policy_cleanup": {
        "task": "backend.apps.user.tasks.user_cleanup_expired_policy",
        "schedule": crontab(minute=0, hour=2),  # 每天凌晨 2 时执行
    },
    "periodic_group_expired_member_cleanup": {
        "task": "backend.apps.group.tasks.group_cleanup_expired_member",
        "schedule": crontab(minute=0, hour=2),  # 每天凌晨 0 时执行
    },
    "periodic_pre_create_audit_model": {
        "task": "backend.audit.tasks.pre_create_audit_model",
        "schedule": crontab(0, 0, day_of_month="25"),  # 每月 25 号执行
    },
    "periodic_generate_action_aggregate": {
        "task": "backend.apps.action.tasks.generate_action_aggregate",
        "schedule": crontab(minute=0, hour="*"),  # 每小时执行
    },
    "periodic_execute_model_change_event": {
        "task": "backend.apps.policy.tasks.execute_model_change_event",
        "schedule": crontab(minute="*/30"),  # 每 30 分钟执行一次
    },
    "periodic_cleanup_finished_model_change_event": {
        "task": "backend.apps.policy.tasks.cleanup_finished_model_change_event",
        "schedule": crontab(minute=0, hour=1),  # 每天凌晨 1 时执行
    },
    "periodic_retry_long_task": {
        "task": "backend.long_task.tasks.retry_long_task",
        "schedule": crontab(minute="*/10"),  # 每 10 分钟执行一次
    },
    "periodic_delete_unreferenced_expressions": {
        "task": "backend.apps.policy.tasks.delete_unreferenced_expressions",
        "schedule": crontab(minute=0, hour=4),  # 每天凌晨 4 时执行
    },
    "periodic_clean_expired_temporary_policies": {
        "task": "backend.apps.temporary_policy.tasks.clean_expired_temporary_policies",
        "schedule": crontab(minute=0, hour="*"),  # 每小时执行
    },
    "periodic_check_user_permission_clean_task": {
        "task": "backend.apps.user.tasks.check_user_permission_clean_task",
        "schedule": crontab(minute=0, hour="*"),  # 每小时执行
    },
    "periodic_clean_user_permission_clean_record": {
        "task": "backend.apps.user.tasks.clean_user_permission_clean_record",
        "schedule": crontab(minute=0, hour=5),  # 每天凌晨 5 时执行
    },
}

# 是否开启初始化分级管理员
ENABLE_INIT_GRADE_MANAGER = env.bool("BKAPP_ENABLE_INIT_GRADE_MANAGER", default=False)
if ENABLE_INIT_GRADE_MANAGER:
    CELERYBEAT_SCHEDULE["periodic_init_biz_grade_manager"] = {
        "task": "backend.apps.role.tasks.InitBizGradeManagerTask",
        "schedule": crontab(minute="*/2"),  # 每 2 分钟执行一次
    }

# 是否开启初始化BCS一级/二级管理员
ENABLE_INIT_BCS_PROJECT_MANAGER = env.bool("BKAPP_ENABLE_INIT_BCS_PROJECT_MANAGER", default=False)
if ENABLE_INIT_BCS_PROJECT_MANAGER:
    CELERYBEAT_SCHEDULE["periodic_init_bcs_manager"] = {
        "task": "backend.apps.role.tasks.InitBcsProjectManagerTask",
        "schedule": crontab(minute="*/2"),  # 每 2 分钟执行一次
    }

# 环境变量中有 rabbitmq 时使用 rabbitmq, 没有时使用 BK_BROKER_URL
# V3 Smart 可能会配 RABBITMQ_HOST 或者 BK_BROKER_URL
# V2 Smart 只有 BK_BROKER_URL
BROKER_URL = env.str("BK_BROKER_URL", default="")
if "RABBITMQ_HOST" in env:
    # rabbitmq as broker
    RABBITMQ_USER = env.str("RABBITMQ_USER", default="")
    RABBITMQ_PASSWORD = env.str("RABBITMQ_PASSWORD", default="")
    RABBITMQ_HOST = env.str("RABBITMQ_HOST", default="")
    RABBITMQ_PORT = env.str("RABBITMQ_PORT", default="")
    RABBITMQ_VHOST = env.str("RABBITMQ_VHOST", default="")
    # rabbitmq tls
    RABBITMQ_TLS_ENABLED = env.bool("RABBITMQ_TLS_ENABLED", default=False)
    RABBITMQ_TLS_CERT_CA_FILE = env.str("RABBITMQ_TLS_CERT_CA_FILE", default="")
    RABBITMQ_TLS_CERT_FILE = env.str("RABBITMQ_TLS_CERT_FILE", default="")
    RABBITMQ_TLS_CERT_KEY_FILE = env.str("RABBITMQ_TLS_CERT_KEY_FILE", default="")
    # ssl.CERT_NONE = 0 / ssl.CERT_OPTIONAL = 1 / ssl.CERT_REQUIRED = 2
    RABBITMQ_TLS_CERT_REQS = ssl.VerifyMode(env.int("RABBITMQ_TLS_CERT_REQS", default=2))

    # Celery Broker URL
    BROKER_URL = f"amqp://{RABBITMQ_USER}:{RABBITMQ_PASSWORD}@{RABBITMQ_HOST}:{RABBITMQ_PORT}/{RABBITMQ_VHOST}"
    # TLS Enabled
    if RABBITMQ_TLS_ENABLED:
        BROKER_URL = f"amqps://{RABBITMQ_USER}:{RABBITMQ_PASSWORD}@{RABBITMQ_HOST}:{RABBITMQ_PORT}/{RABBITMQ_VHOST}"
        BROKER_USE_SSL = {"ca_certs": RABBITMQ_TLS_CERT_CA_FILE, "cert_reqs": RABBITMQ_TLS_CERT_REQS}
        # mTLS
        if RABBITMQ_TLS_CERT_FILE and RABBITMQ_TLS_CERT_KEY_FILE:
            BROKER_USE_SSL["certfile"] = RABBITMQ_TLS_CERT_FILE
            BROKER_USE_SSL["keyfile"] = RABBITMQ_TLS_CERT_KEY_FILE

# tracing: sentry support
SENTRY_DSN = env.str("SENTRY_DSN", default="")
# tracing: otel 相关配置
# if enable, default false
ENABLE_OTEL_TRACE = env.bool("BKAPP_ENABLE_OTEL_TRACE", default=False)
BKAPP_OTEL_SERVICE_NAME = env.str("BKAPP_OTEL_SERVICE_NAME", default="bk-iam-saas")
BKAPP_OTEL_SAMPLER = env.str("BKAPP_OTEL_SAMPLER", default="always_on")
BKAPP_OTEL_GRPC_HOST = env.str("BKAPP_OTEL_GRPC_HOST", default="")
BKAPP_OTEL_DATA_TOKEN = env("BKAPP_OTEL_DATA_TOKEN", default="")
BKAPP_OTEL_INSTRUMENT_DB_API = env.bool("BKAPP_OTEL_INSTRUMENT_DB_API", default=False)
if ENABLE_OTEL_TRACE or SENTRY_DSN:
    INSTALLED_APPS += ("backend.tracing",)

# debug trace 的过期时间
MAX_DEBUG_TRACE_TTL = 7 * 24 * 60 * 60  # 7 天
# debug trace 的最大数量
MAX_DEBUG_TRACE_COUNT = 1000

# profile record
ENABLE_PYINSTRUMENT = env.bool("BKAPP_ENABLE_PYINSTRUMENT", default=False)  # 需要开启时则配置环境变量
PYINSTRUMENT_PROFILE_DIR = os.path.join(BASE_DIR, "profiles")


# ---------------
# app 自定义配置
# ---------------
# 初始化管理员列表，列表中的人员将拥有预发布环境和正式环境的管理员权限
# 注意：请在首次提测和上线前修改，之后的修改将不会生效
INIT_SUPERUSER = []

# version log
VERSION_LOG_MD_FILES_DIR = os.path.join(BASE_DIR, "resources/version_log")

# iam host
BK_IAM_HOST = env.str("BK_IAM_V3_INNER_HOST", default="http://bkiam.service.consul:9081")
BK_IAM_HOST_TYPE = env.str("BKAPP_IAM_HOST_TYPE", default="direct")  # direct/apigateway

# iam engine host
BK_IAM_ENGINE_HOST = env.str("BKAPP_IAM_ENGINE_HOST", default="")
BK_IAM_ENGINE_HOST_TYPE = env.str("BKAPP_IAM_ENGINE_HOST_TYPE", default="direct")  # direct/apigateway

# authorization limit
# 授权对象授权用户组，模板的最大限制
SUBJECT_AUTHORIZATION_LIMIT = {
    # -------- 用户 ---------
    # 用户能加入的分级管理员的最大数量
    "subject_grade_manager_limit": env.int("BKAPP_SUBJECT_GRADE_MANAGER_LIMIT", default=500),
    # -------- 用户组 ---------
    # 用户组能加入同一个系统的权限模板的最大数量
    "default_subject_system_template_limit": env.int("BKAPP_DEFAULT_SUBJECT_SYSTEM_TEMPLATE_LIMIT", default=10),
    "subject_system_template_limit": {
        # key: system_id, value: int
    },  # 系统可自定义配置的 用户组能加入同一个系统的权限模板的最大数量
    # 用户组成员最大数量
    "group_member_limit": env.int("BKAPP_GROUP_MEMBER_LIMIT", default=1000),
    # 用户组单次授权模板数
    "group_auth_template_once_limit": env.int("BKAPP_GROUP_AUTH_TEMPLATE_ONCE_LIMIT", default=10),
    # 用户组单次授权的系统数
    "group_auth_system_once_limit": env.int("BKAPP_GROUP_AUTH_SYSTEM_ONCE_LIMIT", default=10),
    # -------- 分级管理员 ---------
    # 一个分级管理员可创建的用户组个数
    "grade_manager_group_limit": env.int("BKAPP_GRADE_MANAGER_GROUP_LIMIT", default=10000),
    # 一个分级管理员可添加的成员个数
    "grade_manager_member_limit": env.int("BKAPP_GRADE_MANAGER_MEMBER_LIMIT", default=1000),
    # 默认每个系统可创建的分级管理数量
    "default_grade_manager_of_system_limit": env.int("BKAPP_DEFAULT_GRADE_MANAGER_OF_SYSTEM_LIMIT", default=500),
    # 可配置单独指定某些系统可创建的分级管理员数量 其值的格式为：system_id1:number1,system_id2:number2,...
    "grade_manager_of_specified_systems_limit": env.str(
        "BKAPP_GRADE_MANAGER_OF_SPECIFIED_SYSTEMS_LIMIT", default="bk_ci_rbac:30000,bk_lesscode:5000"
    ),
    # 人员模版最大成员数量
    "subject_template_member_limit": env.int("BKAPP_SUBJECT_TEMPLATE_MEMBER_LIMIT", default=1000),
    # 一个分级管理员可创建的人员模版个数
    "grade_manager_subject_template_limit": env.int("BKAPP_GRADE_MANAGER_SUBJECT_TEMPLATE_LIMIT", default=10000),
}
# 授权的实例最大数量限制
AUTHORIZATION_INSTANCE_LIMIT = env.int("BKAPP_AUTHORIZATION_INSTANCE_LIMIT", default=200)
# 策略中实例数量的最大限制
SINGLE_POLICY_MAX_INSTANCES_LIMIT = env.int("BKAPP_SINGLE_POLICY_MAX_INSTANCES_LIMIT", default=10000)
# 一次申请策略中中新增实例数量限制
APPLY_POLICY_ADD_INSTANCES_LIMIT = env.int("BKAPP_APPLY_POLICY_ADD_INSTANCES_LIMIT", default=20)
# 临时权限一个操作最大数量
TEMPORARY_POLICY_LIMIT = env.int("BKAPP_TEMPORARY_POLICY_LIMIT", default=10)
# 最长已过期权限删除期限
MAX_EXPIRED_POLICY_DELETE_TIME = env.int("BKAPP_MAX_EXPIRED_POLICY_DELETE_TIME", default=365 * 24 * 60 * 60)
# 最长已过期临时权限期限
MAX_EXPIRED_TEMPORARY_POLICY_DELETE_TIME = 3 * 24 * 60 * 60  # 3 Days
# 接入系统的资源实例 ID 最大长度，默认 36（已存在长度为 36 的数据）
MAX_LENGTH_OF_RESOURCE_ID = env.int("BKAPP_MAX_LENGTH_OF_RESOURCE_ID", default=36)
# 被删除的 subject 最长保留天数
SUBJECT_DELETE_DAYS = env.int("BKAPP_SUBJECT_DELETE_DAYS", default=30)

# 前端页面功能开关
ENABLE_FRONT_END_FEATURES = {
    "enable_model_build": env.bool("BKAPP_ENABLE_FRONT_END_MODEL_BUILD", default=False),
    "enable_permission_handover": env.bool("BKAPP_ENABLE_FRONT_END_PERMISSION_HANDOVER", default=True),
    "enable_temporary_policy": env.bool("BKAPP_ENABLE_FRONT_END_TEMPORARY_POLICY", default=False),
    "enable_group_instance_search": env.bool("BKAPP_ENABLE_FRONT_END_GROUP_INSTANCE_SEARCH", default=False),
    "enable_organization_count": env.bool("BKAPP_ENABLE_FRONT_END_ORGANIZATION_COUNT", default=False),
    "enable_assistant": env.bool("BKAPP_ENABLE_FRONT_END_ASSISTANT", default=False),
    "enable_bk_notice": env.bool("BKAPP_ENABLE_BK_NOTICE", default=False),
}

# Open API 接入 APIGW 后，需要对 APIGW 请求来源认证，使用公钥解开 jwt
BK_APIGW_PUBLIC_KEY = env.str("BKAPP_APIGW_PUBLIC_KEY", default="")

# apigateway 相关配置
# NOTE: it sdk will read settings.APP_CODE and settings.APP_SECRET, so you should set it
BK_APIGW_NAME = "bk-iam"
BK_API_URL_TMPL = env.str("BK_API_URL_TMPL", default="http://localhost:8080/api/{api_name}/")
BK_IAM_BACKEND_SVC = env.str("BK_IAM_BACKEND_SVC", default="bkiam-web")
BK_IAM_SAAS_API_SVC = env.str("BK_IAM_SAAS_API_SVC", default="bkiam-saas-api")
BK_IAM_ENGINE_SVC = env.str("BK_IAM_ENGINE_SVC", default="bkiam-search-engine")
BK_APIGW_RESOURCE_DOCS_BASE_DIR = os.path.join(BASE_DIR, "resources/apigateway/docs/")

# Requests pool config
REQUESTS_POOL_CONNECTIONS = env.int("REQUESTS_POOL_CONNECTIONS", default=20)
REQUESTS_POOL_MAXSIZE = env.int("REQUESTS_POOL_MAXSIZE", default=20)
REQUESTS_MAX_RETRIES = env.int("REQUESTS_MAX_RETRIES", default=3)

# Init Grade Manger system list
INIT_GRADE_MANAGER_SYSTEM_LIST = env.list(
    "INIT_GRADE_MANAGER_SYSTEM_LIST",
    default=["bk_job", "bk_cmdb", "bk_monitorv3", "bk_log_search", "bk_sops", "bk_nodeman", "bk_gsekit", "bk-bscp"],
)

# disable display systems
HIDDEN_SYSTEM_LIST = env.list("BKAPP_HIDDEN_SYSTEM_LIST", default=["bk_iam", "bk_ci_rbac"])


# role resource relation type 用于自定期权限申请的权限审批
ROLE_RESOURCE_RELATION_TYPE = [
    {"system_id": "bk_cmdb", "type": "biz"},
    {"system_id": "bk_sops", "type": "project"},
    {"system_id": "bk_bcs_app", "type": "project"},
    {"system_id": "bk_monitorv3", "type": "space"},
    {"system_id": "bk_paas3", "type": "application"},
    {"system_id": "bk_dbm", "type": "biz"},
]

ROLE_RESOURCE_RELATION_TYPE_SET = {(item["system_id"], item["type"]) for item in ROLE_RESOURCE_RELATION_TYPE}


# 对接审计中心相关配置，包括注册权限模型到权限中心后台的配置
BK_IAM_SYSTEM_ID = "bk_iam"
if BK_IAM_HOST_TYPE == "direct":
    BK_IAM_USE_APIGATEWAY = False
    BK_IAM_INNER_HOST = BK_IAM_HOST
elif BK_IAM_HOST_TYPE == "apigateway":
    BK_IAM_USE_APIGATEWAY = True
    BK_IAM_APIGATEWAY_URL = BK_IAM_HOST
BK_IAM_MIGRATION_APP_NAME = "iam"
BK_IAM_MIGRATION_JSON_PATH = "resources/iam/"


# IAM metric 接口密码
BK_IAM_METRIC_TOKEN = env.str("BK_IAM_METRIC_TOKEN", default="")


# BCS 初始化 ROLE 网关 api 配置
BK_BCS_APIGW_URL = env.str("BK_BCS_APIGW_URL", default="")


# BK BOT approval 审批机器人通知
BK_BOT_APPROVAL_APIGW_URL = env.str("BK_BOT_APPROVAL_APIGW_URL", default="")


# BK BOT approval 审批机器人通知
BK_IAM_BOT_APPROVAL_CALLBACK_APIGW_URL = env.str("BK_IAM_BOT_APPROVAL_CALLBACK_APIGW_URL", default="")

# 通知的豁免名单，企业内部分人员不接收通知
BK_NOTIFICATION_EXEMPTION_USERS = env.list("BK_NOTIFICATION_EXEMPTION_USERS", default=[])

# 不接收自定义权限续期通知的系统列表
CUSTOM_POLICY_RENEWAL_NOTIFICATION_EXEMPTION_SYSTEMS = env.list(
    "CUSTOM_POLICY_RENEWAL_NOTIFICATION_EXEMPTION_SYSTEMS", default=[]
)

# 文档地址
BK_DOCS_URL_PREFIX = env.str("BK_DOCS_URL_PREFIX", default="https://bk.tencent.com/docs/")


# 全局配置地址
BK_SHARED_RES_URL = env.str("BK_SHARED_RES_URL", default="")

# 不允许作为用户组成员的部门 ID，用英文逗号分割
DEPARTMENT_IDS_NOT_ALLOWED_AS_GROUP_MEMBER = env.str("DEPARTMENT_IDS_NOT_ALLOWED_AS_GROUP_MEMBER", default="")

# 问题反馈地址
BK_CE_URL = env.str("BK_CE_URL", default="https://bk.tencent.com/s-mart/community")

# 接入用户管理的接口 page_size 默认值
USERMGR_DEFAULT_PAGE_SIZE = env.int("BKAPP_USERMGR_DEFAULT_PAGE_SIZE", default=1000)

# 个人中心地址
BK_PERSONAL_CENTER_URL = env.str("BK_PERSONAL_CENTER_URL", default="")

# 应用版本号
BK_APP_VERSION = env.str("BK_APP_VERSION", default="")

# 前端 Trace 上报地址
BK_TRACE_REPORT_URL = env.str("BK_TRACE_REPORT_URL", default="")

# 是否开启超级管理员拥有所有权限配置
ENABLE_ACCESS_SYSTEM_SUPER_PERMISSION_SETTING = env.bool(
    "ENABLE_ACCESS_SYSTEM_SUPER_PERMISSION_SETTING", default=False
)

# PCG 离职交接相关配置
PCG_RESIGN_APP_ID = env.str("PCG_RESIGN_APP_ID", default="")
PCG_RESIGN_APP_SECRET = env.str("PCG_RESIGN_APP_SECRET", default="")
PCG_DEPARTMENT_IDS = env.list("PCG_DEPARTMENT_IDS", cast=int, default=[])

# 是否限制交接权限后重新授权
BKAPP_ENABLE_SUPPRESSION_AFTER_HANDOVER = env.bool("BKAPP_ENABLE_SUPPRESSION_AFTER_HANDOVER", default=False)
# 交接权限后限制重新授权的天数
BKAPP_SUPPRESSION_AFTER_HANDOVER_DAYS = env.int("BKAPP_SUPPRESSION_AFTER_HANDOVER_DAYS", default=15)

# 是否开启权限交接 ITSM 审批流程
ENABLE_HANDOVER_APPROVAL = env.bool("BKAPP_ENABLE_HANDOVER_APPROVAL", default=False)
