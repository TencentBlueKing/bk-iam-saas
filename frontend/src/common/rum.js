/*
 * Tencent is pleased to support the open source community by making
 * 蓝鲸智云-权限中心(BlueKing-IAM) available.
 *
 * Copyright (C) 2021 THL A29 Limited, a Tencent company.  All rights reserved.
 *
 * 蓝鲸智云-权限中心(BlueKing-IAM) is licensed under the MIT License.
 *
 * License for 蓝鲸智云-权限中心(BlueKing-IAM):
 *
 * ---------------------------------------------------
 * Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated
 * documentation files (the "Software"), to deal in the Software without restriction, including without limitation
 * the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and
 * to permit persons to whom the Software is furnished to do so, subject to the following conditions:
 *
 * The above copyright notice and this permission notice shall be included in all copies or substantial portions of
 * the Software.
 *
 * THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO
 * THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
 * AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF
 * CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS
 * IN THE SOFTWARE.
*/

import Vue from 'vue';
import '@blueking/rum-web/dist/bk-rum-web.global.js';
import { vueRouter3Source } from '@blueking/rum-web/dist/vue-router3.js';
import { subEnv } from '@blueking/sub-saas/dist/main.js';

let rumInstance = null;

/**
 * 清洗后端模板注入的运行时字符串，过滤空值与未渲染的模板占位符
 */
const resolveRuntimeValue = value => {
  const normalized = String(value || '').trim();
  return /^\{\{.*\}\}$/.test(normalized) ? '' : normalized;
};

/**
 * 规范化上报根地址：SDK 固定拼接 /v1/rum，若配置已带该后缀则先剥离
 */
const normalizeRumEndpoint = endpoint => resolveRuntimeValue(endpoint).replace(/\/v1\/rum\/?$/i, '');

/**
 * 初始化蓝鲸 RUM Web SDK（全局单实例）
 */
export function initRum ({ router, userId } = {}) {
  const endpoint = normalizeRumEndpoint(window.BK_RUM_REPORT_URL);
  const token = resolveRuntimeValue(window.BK_RUM_REPORT_TOKEN);
  const appName = resolveRuntimeValue(window.BK_APP_CODE);
  const appVersion = resolveRuntimeValue(window.BK_APP_VERSION) || undefined;
  const BkRumWeb = window.BkRumWeb;

  // 仅在非微前端子应用模式且上报配置完整时初始化（SDK 要求同一 window 仅持有一个实例）
  if (rumInstance || subEnv || !BkRumWeb || !/^https?:\/\//i.test(endpoint) || !token || !appName) {
    return;
  }

  try {
    rumInstance = new BkRumWeb({
      application: {
        environment: NODE_ENV === 'production' ? 'production' : 'development',
        name: appName,
        version: appVersion
      },
      context: {
        user: userId ? { id: userId } : undefined
      },
      tracking: {
        blankScreen: {
          rootSelector: '#app'
        },
        view: router
          ? {
            source: vueRouter3Source(router)
          }
          : undefined
      },
      transport: {
        endpoint,
        token
      }
    });
  } catch (error) {
    console.warn('RUM initialization error', error);
    return;
  }

  // 桥接 Vue 2 异常到 RUM，保留原有 errorHandler 或默认控制台输出
  const prevErrorHandler = Vue.config.errorHandler;
  Vue.config.errorHandler = (err, vm, info) => {
    if (rumInstance) {
      rumInstance.reportError(err, {
        attributes: {
          'vue.error_info': info
        }
      });
    }
    if (prevErrorHandler) {
      prevErrorHandler(err, vm, info);
    } else {
      console.error(err);
    }
  };
}
