# OpenSSH 证书 (PROTOCOL.certkeys) 离线结构解析与安全审计器

- **项目编号**：`ssh-cert-openssh-sec-debugger--gem78a3--p08`
- **所属批次**：`20270101-gem-78a3`（P08）
- **类别**：C · 自托管与DevSecOps配置安全审计
- **当前阶段**：V3（已完成）
- **独立评审人数**：1

## 项目简介

100% 浏览器本地离线解码 `ssh-ed25519-cert-v01@openssh.com` 二进制 Wire Format 的交互式安全审计器（SSH-01~SSH-06），覆盖空/特权 Principals、永久/倒置/过长有效期、危险转发 Extensions 与通配 source-address 审计。

## 真实需求证据

企业采用 OpenSSH CA 短生命周期证书替代静态 authorized_keys 时，若签发脚本遗漏 principals（空列表即通配任意系统用户）、设置 forever 有效期或开启 permit-agent-forwarding/permit-port-forwarding，将造成严重横向移动风险。

## V3 评审修复与复验记录

响应独立评审高危安全意见：(1) 新增 `escHtml()` 对全部动态渲染字段（keyId、principals、criticalOptions、extensions、报错信息）严格转义，彻底消除 DOM XSS；(2) `makeReader()` 全面增加 Wire 长度越界与截断保护；(3) 扩展 SSH-04 倒置有效期、SSH-05 `permit-port-forwarding`/`permit-X11-forwarding` 与 SSH-06 通配 `0.0.0.0/0`/`::/0` 检测。Node VM 复验全通过。

## 权威参照

- [OpenSSH PROTOCOL.certkeys Specification](https://cvsweb.openbsd.org/src/usr.bin/ssh/PROTOCOL.certkeys?rev=HEAD)
- [OpenSSH ssh-keygen(1) Manual — Certificates](https://man.openbsd.org/ssh-keygen#CERTIFICATES)
- [Smallstep — If you're not using SSH certificates you're doing SSH wrong](https://smallstep.com/blog/use-ssh-certificates/)
