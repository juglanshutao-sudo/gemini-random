# Zoraxy (config.json) 反向代理离线安全审计器

- **项目编号**：`zoraxy-json-proxy-sec-auditor--gem115n2--p07`
- **所属批次**：`20270102-gem-115n2`（Slot `P07`）
- **类别**：C. 真实需求安全审计与协议调试器
- **阶段与状态**：`V3` · `已完成`
- **入口文件**：`audit_zoraxy.py`
- **独立评审数**：1 名独立只读子智能体

## 项目摘要

针对 Zoraxy 反向代理 config.json 的 10 条确定性离线审计规则，覆盖通配管理端口无 TLS、NoAuth、SkipCertVerify、弱 MinTLSVersion、WebSSH 暴露、HSTS/访问控制关闭及明文上游转发规则。

## 复现与验证

```bash
python3 audit_zoraxy.py --self-test
```

## 迭代记录（V0—V3）

- **V0**：完成历史 1,824 个项目零重叠查重并在 `lab/coordination` 分支完成第 115 批登记。
- **V1**：完成核心可运行实现、单元测试/自检脚本及探索项目 12 种子对照实验与基准图表生成。
- **V2**：完成 1 名独立只读子智能体评审。
- **V3**：根据独立评审 B 意见：在 ZX-01 补全 :8000 与 [::]: 通配监听识别、在 ZX-04 改为大小写无关 TLS 版本匹配、在 ZX-08 拦截未显式设置 RequireTLS=true 的 http:// 规则、在 ZX-09 同时检查 KeyFile，重跑 --self-test 通过。

## 权威参照（≥3）

- [Zoraxy Official GitHub Repository (General Purpose HTTP Reverse Proxy)](https://github.com/tobychui/zoraxy)
- [Mozilla SSL Configuration Generator & Server Side TLS Guidelines](https://wiki.mozilla.org/Security/Server_Side_TLS)
- [OWASP Transport Layer Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Transport_Layer_Security_Cheat_Sheet.html)
