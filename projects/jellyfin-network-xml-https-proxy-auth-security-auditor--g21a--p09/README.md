# Jellyfin network.xml 离线安全配置审计器

- **批次 / 槽位**: `20261230-g21a` / `P09`
- **分类**: `C` ｜ **探索研发**: `False` ｜ **真实需求**: `True`
- **入口**: `src/auditor.py` ｜ **阶段**: `V3` ｜ **视觉验收**: `not_applicable_cli_only`

## 简介

离线审计 Jellyfin network.xml，阻断 DOCTYPE/ENTITY XXE 注入，支持命名空间剥离与大小写无关标签查找，检查远程 HTTPS、过宽 KnownProxies CIDR 与空白 RemoteIPFilter。

## 核心机制

解析前阻断 XXE 声明，基于本地名匹配消除命名空间与大小写绕过，并对标准本机反代硬化拓扑消除 JF-TLS-002 误报。

## V2 基准与测试结果

通过 XXE 阻断、XML 命名空间、CIDR 分裂通配代理与标准反代零误报单测。

## V2 独立对抗评审整改摘要

- 阻断 DOCTYPE/ENTITY XXE，剥离命名空间与大小写。
- 使用 ipaddress 识别 /0–/7 超网与宽私网代理，过滤空白 RemoteIPFilter 并加入 --fail-on。

## 公开可核验真实需求证据

- https://github.com/jellyfin/jellyfin/security/advisories/GHSA-jh22-fw8w-2v9x
- https://github.com/jellyfin/jellyfin/security/advisories/GHSA-j2hf-x4q5-47j3
- https://github.com/jellyfin/jellyfin/security/advisories/GHSA-2c3c-r7gp-q32m
- https://github.com/jellyfin/jellyfin/security/advisories/GHSA-jg92-mrxq-vv75
- https://www.cve.org/CVERecord?id=CVE-2026-126499

## 参考项目与文献

- https://jellyfin.org/docs/general/post-install/networking/
- https://jellyfin.org/docs/general/post-install/networking/reverse-proxy/
- https://jellyfin.org/docs/general/post-install/networking/advanced/monitoring/
- https://jellyfin.org/docs/general/post-install/networking/reverse-proxy/caddy/
