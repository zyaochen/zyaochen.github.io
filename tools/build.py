#!/usr/bin/env python3
"""Generate the showcase index.html from local clones of the series repos.

Usage:
  python3 tools/build.py <dir>          write index.html from the clones under <dir>
  python3 tools/build.py <dir> --check  exit 1 if the committed index.html differs
  python3 tools/build.py --repos        print the repos to clone under <dir>

Chapter links point to each repo's online edition (MkDocs on GitHub Pages,
https://zyaochen.github.io/<repo>/<chapter>/), not to the Markdown on GitHub.
"""

import difflib
import json
import re
import sys
from html import escape
from pathlib import Path

ROOT = None  # set in main() from the command line
TOOLS = Path(__file__).resolve().parent
OUT = TOOLS.parent
GH = "https://github.com/zyaochen"
COLAB = "https://colab.research.google.com/github/zyaochen"
SITE = "https://zyaochen.github.io"
PLANNED = "\n> 本篇待写"  # placeholder pages for chapters not written yet

ATLAS = {
    "repo": "llm-atlas",
    "name": "LLM 长文",
    "unit": "篇",
    "wide": True,
    "desc": "从原理到工程的中文长文：地基层讲 token、注意力和数学，系统层讲训练、推理与部署，工程层讲 Agent、RAG、评测和安全，场景层落到运维等具体业务，另有论文清单和效率全景图两篇索引。每篇自成一体，配大量示意图。",
    "book": "{n} 篇 + 1 篇总览（LLM-00）",
    "code": None,
    "meta": [
        ("配图", "{figs} 张，绝大多数由飞书画板导出"),
        ("注意", "工作中的内部案例没有收录，编号保留空缺；LLM-04、LLM-09 是两本书的精读笔记"),
    ],
    "btn3": ("必读论文清单", f"{SITE}/llm-atlas/15-papers/"),
}

SERIES = [
    ATLAS,
    {
        "repo": "zero-to-llm",
        "name": "从零掌握大模型",
        "unit": "篇",
        "wide": True,
        "desc": "从矩阵乘法一路讲到推理服务、RAG、Agent 和工程交付，七层由浅入深。每个技术决策都落到效果、显存、时延、成本四笔账上算清楚；正文里的表格和结论都来自代码的真实输出。",
        "book": "{n} 篇正文 + 1 篇总览（ZTL-00）",
        "code": "{ex} 段可运行代码，{nb} 个 Colab notebook；<code>tools/verify.py</code> 逐段运行并和正文贴出的输出逐字核对",
        "meta": [
            (
                "运行环境",
                "只要 CPU；Python ≥ 3.10，9 篇需要 PyTorch CPU 版，其余 21 篇只依赖 NumPy 或标准库",
            ),
            (
                "注意",
                "后半部分业务场景的流量与单价为建模设定，核心对比由确定性仿真或算法脚本实算产出",
            ),
        ],
        "btn3": (
            "看核对脚本",
            "https://github.com/zyaochen/zero-to-llm/blob/main/tools/verify.py",
        ),
    },
    {
        "repo": "zero-to-vllm",
        "name": "从 0 开始 vLLM",
        "desc": "按章拆 vLLM：显存账本、调度与抢占、Paged KV、前缀缓存、PD 分离、LoRA，再到 DeepSeek / Qwen 部署实战和 Embedding / Rerank 服务。",
        "meta": [
            (
                "版本基线",
                "vLLM v0.32.0 / <code>0d6f92a</code>（01–26 章）；v0.35.0 / <code>6f7845a</code>（27 章起，2026-12-11）",
            ),
            (
                "运行环境",
                "<code>sim_*.py</code> 在 CPU 上跑（Python ≥ 3.11）；<code>gpu_*.py</code> 和起服脚本要 GPU",
            ),
        ],
    },
    {
        "repo": "zero-to-sglang",
        "name": "从 0 开始 SGLang",
        "desc": "按章拆 SGLang：内存池与页表、RadixAttention、overlap 调度与 CUDA Graph、HiCache 三层 KV 缓存、PD 分离、Embedding / Rerank 服务。",
        "meta": [
            (
                "版本基线",
                "SGLang v0.5.22 / <code>8fabf5e</code>（01–25 章）；v1.0.0 / <code>13e05b5</code>（26 章起，2026-12-11）",
            ),
            ("运行环境", "CPU 练习需要 Python ≥ 3.10 + numpy"),
        ],
    },
    {
        "repo": "zero-to-llama",
        "name": "从 0 开始 llama.cpp",
        "desc": "按章拆 llama.cpp：GGUF / GGML 结构、内存与带宽预测器、量化对照、CPU 调优、投机解码。实测数字来自一台 4 vCPU / 8 GB、没有 GPU 的机器。",
        "meta": [
            (
                "版本基线",
                "llama.cpp v0.8.0 / <code>0ec4027</code>（01–22 章）；v1.1.1 / b13171 / <code>5303dd9</code>（23 章起，2026-12-11）",
            ),
            ("运行环境", "Python ≥ 3.9 标准库，不装 <code>gguf</code> 包也能读 GGUF"),
        ],
    },
    {
        "repo": "zero-to-gpu",
        "name": "从 0 开始 GPU 优化",
        "desc": "从硬件到集群：性能账本、访存与 GEMM、Tensor Core、PCIe / NVLink / RDMA、NCCL、K8s 调度、可靠性、MoE 专家并行和推理系统。",
        "meta": [
            ("版本基线", "CUDA 13.4 Update 2，PyTorch 2.15.0，NCCL 2.32.3"),
            (
                "运行环境",
                "<code>sim_*.py</code> 只需 Python ≥ 3.10 标准库（CPU 可跑完全部章节）；<code>*.cu</code> 和 <code>gpu_*.py</code> 要 GPU",
            ),
        ],
    },
    {
        "repo": "zero-to-rl",
        "name": "从 0 开始后训练与 RL 系统",
        "desc": "从单卡 SFT / LoRA 显存账到 512 卡 Agentic RL 集群：DPO、PPO、GRPO / DAPO、verl / OpenRLHF 异构分离、NCCL 权重同步、长尾 Rollout 气泡与稳定性交付。",
        "meta": [
            ("配图", "{figs} 张，由 lark-figure 从 spec 生成"),
            (
                "运行环境",
                "<code>sim_*.py</code> 只需 Python ≥ 3.10 标准库（CPU 可跑完 18 章与 213 个单测）",
            ),
        ],
        "btn3": (
            "在 Colab 打开第 1 章",
            f"{COLAB}/zero-to-rl/blob/main/colab/01-posttrain-ledger.ipynb",
        ),
    },
    {
        "repo": "zero-to-agent",
        "name": "从 0 开始 Agent 运行时",
        "desc": "从最小消息状态机到生产级长运行 Agent：上下文四区预算、前缀缓存经济、历史压缩、MCP 按需加载、幂等恢复、分层记忆、沙箱审批门、多 Agent 隔离与 Eval 治理。",
        "meta": [
            ("配图", "{figs} 张，由 lark-figure 从 spec 生成"),
            (
                "运行环境",
                "<code>sim_*.py</code> 只需 Python ≥ 3.10 标准库（CPU 可跑完 16 章与 185 个单测）",
            ),
        ],
        "btn3": (
            "在 Colab 打开第 2 章",
            f"{COLAB}/zero-to-agent/blob/main/colab/02-context-budget-economics.ipynb",
        ),
    },
]

NGINX = {
    "repo": "nginx-devops",
    "name": "nginx 运维篇、开发篇与云原生篇",
    "wide": True,
    "branch": "master",
    "folders": [("ops", "运维篇"), ("dev", "开发篇"), ("cloud", "云原生篇")],
    "desc": "按 nginx 1.31.10 源码讲清配置在源码里实际怎么生效：运维篇从安装、路由、反向代理、负载均衡、缓存、限流讲到四层代理和排障，开发篇从源码地图、内存池、事件循环、HTTP 阶段讲到自己写一个模块，云原生篇把 nginx 放进 Kubernetes，讲容器、服务发现、Gateway API、配置下发、证书、可观测和扩展，最后一章梳理 nginx 面对的竞品与压力。",
    "book": "{n} 章：运维篇 13 章、开发篇 10 章、云原生篇 8 章",
    "code": "{labs} 个实验目录，每章一个，另有云原生篇的冒烟实验；<code>tools/verify_labs.sh</code> 运行实验并和正文引用的输出逐行比对",
    "meta": [
        ("版本基线", "nginx 1.31.10（mainline，2026-11-23），引用的源码片段逐行核对过"),
        (
            "运行环境",
            "C 编译器、make、OpenSSL 3 和 PCRE2，运维篇和开发篇的实验只在 macOS arm64 上跑过，不支持 Windows；云原生篇的实验要一台装了 docker 和 kind 的 Linux 机器",
        ),
    ],
    "btn3": ("看实验", "https://github.com/zyaochen/nginx-devops/tree/master/labs"),
}

SRE = {
    "repo": "sre-runbook",
    "name": "SRE-RunBook",
    "unit": "篇",
    "wide": True,
    "desc": "以四步主线组织可靠性工作：先写下目标（SLO、RTO/RPO），再按统一口径和粒度量出现状，算出差距，并持续收回。全书覆盖地基（SLO 算术、故障域、排障、告警、事故与变更）、韧性（容灾、多活、切流、数据面与演练）、云原生（控制器、网格、IaC 与云故障）以及 AI 时代的运维工程与大规模组织演进，每篇附可直接照做的排障清单。",
    "book": "{n} 篇：31 篇正文 + 2 篇索引卷（清单总表与公开事故案例库、可靠性算术速查），另有总览",
    "code": None,
    "meta": [
        ("配图", "{figs} 张，从 spec 生成，SVG 提交在仓库里"),
        (
            "来源",
            "只用公开资料：书、论文、标准文档和各家公开的事故报告；算例可复算，示意数字已标明",
        ),
        (
            "复算脚本",
            "<code>tools/arith.py</code> 与 <code>calc/01–26, 29–33.py</code> 只用标准库，书里的算例由单测逐个断言",
        ),
        (
            "工程模板",
            f'<a href="{GH}/sre-runbook/tree/main/templates">templates/</a>：5 份即用文档模板（PRR、SLO 政策、无责复盘、战情室/交接单、Game Day）+ 4 份最小配置样板（Prometheus 燃烧率、OTel 背压、K8s 优雅启停、Go 重试预算）',
        ),
        (
            "前沿观测",
            f'<a href="{GH}/sre-runbook/tree/main/radar">radar/</a>：轻量追踪 AI 时代 SRE 基准水位、Google SRE 第二版、DORA 实证与 USENIX SREcon 一线实践，成熟后按三条毕业门槛并入正传',
        ),
    ],
    "btn3": ("清单总表与案例库", f"{SITE}/sre-runbook/27-runbook-index/"),
    "btn4": ("交互游乐场（9 大实验）", f"{SITE}/sre-runbook/playground/"),
}

NET = {
    "repo": "sre-network",
    "name": "SRE-Network",
    "unit": "篇",
    "wide": True,
    "desc": "沿着数据包从单机内核走到跨洲骨干网与万卡集群的路径，讲清网络故障怎么发生、怎么收敛。内容依次覆盖协议栈基础（MTU、ECMP、TCP/QUIC、Linux 网络栈）、数据中心（Clos、eBGP+BFD、EVPN/DPU、微突发）、多数据中心（骨干网、公网 BGP/Anycast、多活与 DDoS）、云原生网络（CNI、eBPF、Gateway/Mesh、DNS/xDS、IPv6 双栈/NAT64）以及 AI 集合通信与 RoCEv2/RDMA 运维。",
    "book": "{n} 篇：22 篇正文 + 2 篇索引卷（排障清单总表与公开网络事故、网络工程算术速查），另有总览（NET-00）",
    "code": None,
    "meta": [
        ("配图", "{figs} 张，从 spec 生成，SVG 提交在仓库里"),
        (
            "来源",
            "只用公开来源：IETF RFC、IEEE / IBTA / UEC 标准、SIGCOMM / NSDI 论文与公开故障报告",
        ),
        (
            "复算脚本",
            "<code>tools/arith.py</code> 与 <code>calc/01–20, 23–24.py</code> 覆盖 BDP、微突发、ECMP 碰撞、PFC 水线、DNS/xDS 风暴、IPv6 NDP/NAT64 与集合通信耗时，只用标准库",
        ),
    ],
    "btn3": ("排障总表与事故库", f"{SITE}/sre-network/21-runbook-outage-index/"),
    "btn4": ("交互游乐场（9 大实验）", f"{SITE}/sre-network/playground/"),
}

SYS = {
    "repo": "sre-system",
    "name": "SRE-System",
    "unit": "篇",
    "wide": True,
    "desc": "深入 Linux 单机内核、虚拟化、容器运行时与 AI 算力节点的底层故障机制。依次展开 CPU/调度/内存/存储 I/O 与 eBPF 剖析、NUMA/PCIe/KVM/VFIO、机群内核升级与精准时间同步（NTP/chrony/PTP/GNSS/闰秒）、Namespace/cgroups v2/容器存储与微虚机沙箱、Kubernetes 拓扑调度与在离线混部，以及多卡 GPU 节点、高速 Checkpoint 与静默硬件错误治理。",
    "book": "{n} 篇：22 篇正文 + 2 篇索引卷（系统排障总表与案例库、系统工程算术速查），另有总览（SYS-00）",
    "code": None,
    "meta": [
        ("配图", "{figs} 张，从 spec 生成，SVG 提交在仓库里"),
        (
            "来源",
            "只用公开来源：硬件与总线规范、SOSP / OSDI / EuroSys / FAST 论文、Linux / K8s 文档与公开故障复盘",
        ),
        (
            "复算脚本",
            "<code>tools/arith.py</code> 与 <code>calc/01–20, 23–24.py</code> 覆盖扩展律、CFS 节流、页表与脏页墙、NVMe 写放大、机群内核升级、晶振漂移/PTP 误差与闰秒 Smear 算术，只用标准库",
        ),
    ],
    "btn3": ("排障总表与案例库", f"{SITE}/sre-system/21-system-runbook-index/"),
    "btn4": ("交互游乐场（9 大实验）", f"{SITE}/sre-system/playground/"),
}

DATA = {
    "repo": "sre-data",
    "name": "SRE-Data",
    "unit": "篇",
    "wide": True,
    "desc": "从单机存储引擎到跨地域分布式数据面，拆解持久化、复制、一致性与恢复的真实边界。覆盖 B+Tree/LSM/WAL 与 MVCC 并发控制、Raft 共识与时钟租约、主从高可用/在线 DDL/跨大版本升级与云盘突发/分布式 SQL 与多活对账、Redis/Kafka/列存与检索运维，以及面向 AI 的对象存储、并行文件系统、湖仓、向量检索与无主复制/有状态流处理专题。",
    "book": "{n} 篇：24 篇正文 + 2 篇索引卷（数据排障总表与案例库、数据与存储算术速查），另有总览（DATA-00）",
    "code": None,
    "meta": [
        ("配图", "{figs} 张，从 spec 生成，SVG 提交在仓库里"),
        (
            "来源",
            "只用公开来源：数据库与存储论文（SIGMOD / VLDB / OSDI / FAST）、官方文档与公开故障复盘",
        ),
        (
            "复算脚本",
            "<code>tools/arith.py</code> 与 <code>calc/01–20, 23–26.py</code> 覆盖 RUM 写放大、连接池排队、法定人数容错、复制延迟、并行文件系统 MDS、DB 大版本升级 WAL 堆积与云盘突发积分，只用标准库",
        ),
    ],
    "btn3": ("排障总表与案例库", f"{SITE}/sre-data/21-data-runbook-index/"),
    "btn4": ("交互游乐场（9 大实验）", f"{SITE}/sre-data/playground/"),
}

SEC = {
    "repo": "sre-security",
    "name": "SRE-Security",
    "unit": "篇",
    "wide": True,
    "desc": "把安全机制放在生产高可用视角下审视：既讲如何收紧信任边界，也讲安全组件自身失效时如何避免集群自锁。全书涵盖工程密码学与 TLS/PKI/KMS、OIDC/SPIFFE 零信任与动态凭据、Linux 权限/LSM/eBPF 运行时防护与审计、Kubernetes 控制面与软件供应链、破坏性攻击下的不可变保险库/洁净室恢复与数据主权治理，以及机密计算、模型权重保护与 Agent 执行隔离。",
    "book": "{n} 篇：22 篇正文 + 2 篇索引卷（安全排障总表与案例库、安全工程算术速查），另有总览（SEC-00）",
    "code": None,
    "meta": [
        ("配图", "{figs} 张，从 spec 生成，SVG 提交在仓库里"),
        (
            "来源",
            "只用公开来源：NIST / IETF RFC 标准、USENIX Security / IEEE S&P / CCS 论文、CNCF / Linux 文档与公开安全事件报告",
        ),
        (
            "复算脚本",
            "<code>tools/arith.py</code> 与 <code>calc/01–20, 23–24.py</code> 覆盖密码熵与生日界、TLS 握手开销、证书轮换窗口、JWKS 击穿、KMS 信封降频、Webhook 级联可用性、洁净室恢复与多 Agent 零信任证据算术，只用标准库",
        ),
    ],
    "btn3": ("排障总表与案例库", f"{SITE}/sre-security/21-security-runbook-index/"),
    "btn4": ("交互游乐场（9 大实验）", f"{SITE}/sre-security/playground/"),
}

OBS = {
    "repo": "sre-observability",
    "name": "SRE-Observability",
    "unit": "篇",
    "wide": True,
    "desc": "讨论如何让监控系统在故障期间依然可信、可读且成本可控。从直方图数学、OpenTelemetry 采集背压、eBPF 遥测与监控自身故障域出发，依次展开时序引擎与高基数治理、列存日志与尾部采样追踪、持续性能剖析与变更定界、看板认知负荷，以及万卡硬件、大模型推理遥测、Agent 观测语义契约与可观测性成本治理。",
    "book": "{n} 篇：21 篇正文 + 2 篇索引卷（可观测性排障总表与案例库、可观测性算术速查），另有总览（OBS-00）",
    "code": None,
    "meta": [
        ("配图", "{figs} 张，从 spec 生成，SVG 提交在仓库里"),
        (
            "来源",
            "只用公开来源：W3C / OpenTelemetry 规范、VLDB / SIGMOD / OSDI / NSDI 论文、开源引擎文档与公开故障复盘",
        ),
        (
            "复算脚本",
            "<code>tools/arith.py</code> 与 <code>calc/01–20, 23.py</code> 覆盖直方图桶误差、Little 定律队列缓冲、高基数序列膨胀、尾部采样留存、多窗口燃烧率、Agent 契约漂移与监控单位成本，只用标准库",
        ),
    ],
    "btn3": ("排障总表与案例库", f"{SITE}/sre-observability/21-observability-runbook-index/"),
    "btn4": ("交互游乐场（9 大实验）", f"{SITE}/sre-observability/playground/"),
}

CTL = {
    "repo": "sre-control",
    "name": "SRE-Control",
    "unit": "篇",
    "wide": True,
    "desc": "把限流、弃载、重试、熔断、扩缩、发布和切流统一放进「传感、控制器、执行器」的反馈回路里分析，重点拆解时延、振荡与自动化爆炸半径。涵盖排队论与亚稳态故障、自适应并发限制与重试预算、HPA/KEDA 与 Kubernetes 控制面过载、渐进发布与金丝雀序贯检验，以及功率封顶、训练作业控制与全局切流。",
    "book": "{n} 篇：21 篇正文 + 2 篇索引卷（控制面 Runbook 总表与控制器失效案例库、控制工程算术速查），另有总览（CTL-00）",
    "code": None,
    "meta": [
        ("配图", "{figs} 张，从 spec 生成，SVG 提交在仓库里"),
        (
            "来源",
            "只用公开来源：IETF RFC、学术论文、开源项目文档与源码和公开事故复盘",
        ),
        (
            "复算脚本",
            "<code>tools/arith.py</code> 与 <code>calc/01–20, 23.py</code> 覆盖利特尔定律与排队尾延迟、重试放大与重试预算、HPA 期望副本、金丝雀样本量与 SPRT、功率封顶与概率型 Agent Simplex 安全壳，只用标准库",
        ),
    ],
    "btn3": ("Runbook 总表与案例库", f"{SITE}/sre-control/21-control-runbook-index/"),
    "btn4": ("交互游乐场（9 大实验）", f"{SITE}/sre-control/playground/"),
}

FAC = {
    "repo": "sre-facility",
    "name": "SRE-Facility",
    "unit": "篇",
    "wide": True,
    "desc": "软件层的多副本和跨区切流都默认底层物理故障域彼此独立，本书讲清这个假设在哪里成立、又在哪些环节会被打破。内容覆盖供配电冗余与 UPS/柴发、风冷/液冷与失冷热时间常数、火灾/自然灾害与物理故障域、硬件故障率/老化/RMA 与固件管理，以及百千瓦 GPU 机柜供配电散热、400G/800G 光模块可靠性、电力供应链与能效口径。",
    "book": "{n} 篇：21 篇正文 + 2 篇索引卷（设施 Runbook 总表与公开设施事故案例库、设施工程算术速查），另有总览（FAC-00）",
    "code": None,
    "meta": [
        ("配图", "{figs} 张，从 spec 生成，SVG 提交在仓库里"),
        (
            "来源",
            "只用公开来源：Uptime Institute / ASHRAE / IEC / NFPA / NERC 标准与报告、会议论文、厂商公告和公开事故复盘",
        ),
        (
            "复算脚本",
            "<code>tools/arith.py</code> 与 <code>calc/01–21, 23.py</code> 覆盖冗余失去一路后的负载率、柴发切换时序、组合可用性、失冷升温、万卡光模块 MTBI 与备件池，只用标准库",
        ),
    ],
    "btn3": ("Runbook 总表与案例库", f"{SITE}/sre-facility/21-facility-runbook-index/"),
    "btn4": ("交互游乐场（9 大实验）", f"{SITE}/sre-facility/playground/"),
}

AI = {
    "repo": "sre-ai-infra",
    "name": "SRE-AI Infra",
    "unit": "篇",
    "wide": True,
    "desc": "聚焦大规模模型训练与在线推理集群的可靠性与成本工程。全书涵盖 GPU 池化/Gang 调度与拓扑感知、分布式训练容错/慢卡/静默损坏与检查点 ETTR、推理排队/PD 分离/KV 缓存复用/投机解码与权重冷启动、模型网关限流与量化评测门禁，以及多模态、Agent 运行时容错、单位 Token 成本与多区域容灾。",
    "book": "{n} 篇：27 篇正文 + 2 篇索引卷（AI 基础设施 Runbook 总表与公开事故案例库、可靠性算术速查），另有总览（AI-00）",
    "code": None,
    "meta": [
        ("配图", "{figs} 张，从 spec 生成，SVG 提交在仓库里"),
        (
            "来源",
            "只用公开来源：OSDI / SOSP / NSDI / MLSys 等顶会论文、vLLM / SGLang / Kueue 等开源源码与文档和公开事故复盘",
        ),
        (
            "复算脚本",
            "<code>tools/arith.py</code> 与 <code>calc/01–20, 23–29.py</code> 覆盖整机碎片、ETTR、KV 显存、PD 配比、MoE EP 路由、RL 训推一体与单位 Token 成本，只用标准库",
        ),
    ],
    "btn3": ("Runbook 总表与案例库", f"{SITE}/sre-ai-infra/21-ai-runbook-index/"),
    "btn4": ("交互游乐场（9 大实验）", f"{SITE}/sre-ai-infra/playground/"),
}

RT = {
    "repo": "sre-runtime",
    "name": "SRE-Runtime",
    "unit": "篇",
    "wide": True,
    "desc": "把镜头拉回到线上服务进程内部，拆解内存、并发、协议客户端与异步任务引发的真实故障。依次覆盖 JVM/Go/Python/Node.js/C++/Rust 的堆与原生分配器、线程池/事件循环/Tokio 异步执行器与进程内背压、HTTP/gRPC 连接池与序列化/解析器 CPU 耗尽、消息消费/定时任务/持久化工作流与协议演进，以及优雅启停、低开销活体诊断和进程自保。",
    "book": "{n} 篇：21 篇正文 + 2 篇索引卷（运行时 Runbook 总表与公开事故案例库、运行时算术速查），另有总览（RT-00）",
    "code": None,
    "meta": [
        ("配图", "{figs} 张，从 spec 生成，SVG 提交在仓库里"),
        (
            "来源",
            "只用公开来源：语言运行时源码与官方文档、IETF RFC、开源项目 Issue/PR 和公开事故复盘",
        ),
        (
            "复算脚本",
            "<code>tools/arith.py</code> 与 <code>calc/01–20, 23.py</code> 覆盖 GC 停顿、连接池排队、重平衡风暴、C++/Rust 分配器与 Tokio 阻塞算术，只用标准库",
        ),
    ],
    "btn3": ("Runbook 总表与案例库", f"{SITE}/sre-runtime/21-runtime-runbook-index/"),
    "btn4": ("交互游乐场（9 大实验）", f"{SITE}/sre-runtime/playground/"),
}

PLT = {
    "repo": "sre-platform",
    "name": "SRE-Platform",
    "unit": "篇",
    "wide": True,
    "desc": "讨论支撑业务运行的基础设施平台与交付体系如何在大规模变更和区域故障下保持稳定。涵盖 IaC 状态切分与漂移治理、CI/CD 自依赖破局与大规模镜像/GitOps 分发、多集群 Cell 化舰队升级、租户隔离与 Kubernetes 有状态平台（Local NVMe PV / DB Operator / Fencing）、容量建模/生产压测与云配额成本权衡，以及混沌演练、隐蔽依赖审计、区域级零依赖冷启动与计划内大规模迁移退服。",
    "book": "{n} 篇：22 篇正文 + 2 篇索引卷（平台工程 Runbook 总表与公开事故案例库、可靠性算术速查），另有总览（PLT-00）",
    "code": None,
    "meta": [
        ("配图", "{figs} 张，从 spec 生成，SVG 提交在仓库里"),
        (
            "来源",
            "只用公开来源：云厂商官方事故复盘、Terraform / Kubernetes / Argo CD / Envoy / Karpenter / CloudNativePG 等开源文档与安全公告",
        ),
        (
            "复算脚本",
            "<code>tools/arith.py</code> 与 <code>calc/01–20, 23–24.py</code> 覆盖状态锁排队、爆炸半径、镜像分发、N+1/FinOps、冷启动放大、迁移追平回本与 Local PV 重建丢多数派算术，只用标准库",
        ),
    ],
    "btn3": ("Runbook 总表与案例库", f"{SITE}/sre-platform/21-platform-runbook-index/"),
    "btn4": ("交互游乐场（9 大实验）", f"{SITE}/sre-platform/playground/"),
}

EDGE = {
    "repo": "sre-edge",
    "name": "SRE-Edge",
    "unit": "篇",
    "wide": True,
    "desc": "聚焦中心数据中心机房之外的全球边缘、CDN 与端侧故障面。依次展开 Anycast/DNS 调度与多 CDN 切换、多级缓存/防投毒/请求合并与全局失效、边缘沙箱计算/状态同步、L7 防护与百万级有状态长连接（WebSocket/SSE/LLM 流式）网关、移动端弱网/重试预算/灰度发布与离线同步，以及全球 RUM 拨测、边缘日志降本、95 计费优化和整网逃逸演练。",
    "book": "{n} 篇：21 篇正文 + 2 篇索引卷（边缘排障 Runbook 总表与公开事故案例库、边缘可靠性算术速查），另有总览（EDGE-00）",
    "code": None,
    "meta": [
        ("配图", "{figs} 张，从 spec 生成，SVG 提交在仓库里"),
        (
            "来源",
            "只用公开来源：IETF RFC / W3C 规范、ACM SIGCOMM / NSDI 论文、CDN 与云厂商公开事故复盘和开源源码文档",
        ),
        (
            "复算脚本",
            "<code>tools/arith.py</code> 与 <code>calc/01–20, 23.py</code> 覆盖 DNS TTL 排空、回源倍率、重试放大、RUM 幸存者偏差、95 计费突增、单 POP 溢出与百万长连接慢消费/重连惊群算术，只用标准库",
        ),
    ],
    "btn3": ("Runbook 总表与案例库", f"{SITE}/sre-edge/21-edge-runbook-index/"),
    "btn4": ("交互游乐场（9 大实验）", f"{SITE}/sre-edge/playground/"),
}

SRE_BOOKS = [SRE, NET, SYS, DATA, SEC, OBS, CTL, FAC, AI, RT, PLT, EDGE]

DIST = {
    "repo": "distributed-algorithms",
    "name": "分布式算法演进录",
    "unit": "篇",
    "wide": True,
    "desc": "沿着「旧方案撞墙 → 新算法破局 → 企业源码级魔改 → 场景选型与仿真」一条因果主线，梳理 1978–2026 年主流分布式算法的历史起源与工业分叉。覆盖逻辑时钟与 TrueTime/HLC、FLP/CAP/PACELC、Paxos/VR/ZAB/EPaxos、Raft 原理与八大工业实现魔改、Flexible Paxos 与存算分离、一致性哈希与 Dynamo、CRDT、2PC/分布式事务、租约与 Redlock 论战、Gossip/SWIM、Chandy-Lamport 流式快照、PBFT 到 HotStuff 以及 TLA+/DST/Jepsen。",
    "book": "{n} 篇：18 篇正文 + 5 篇前沿番外 + 1 篇全景选型速查（演进谱系、22 套工业系统基因总表与反例清单），另有总览（DIST-00）",
    "code": None,
    "meta": [
        (
            "配图",
            "{figs} 张，纯标准库手绘风引擎 <code>tools/sketch_svg.py</code> 确定性生成，SVG 提交在仓库里",
        ),
        (
            "配套仿真",
            "<code>tools/sim.py</code> 内置 23 个零依赖 Python 仿真，复现 Paxos 活锁、Raft Figure 8、一致性哈希偏斜与 DST 种子回放",
        ),
        (
            "来源",
            "只用公开论文、开源源码与官方架构文档；教学算例标明示意，专注分布式算法原理、工业魔改与仿真验证",
        ),
    ],
    "btn3": ("全景选型与企业魔改总表", f"{SITE}/distributed-algorithms/19-selection-atlas/"),
    "btn4": ("交互游乐场（24 大实验）", f"{SITE}/distributed-algorithms/playground/"),
}

OUTAGE = {
    "repo": "outage-anatomy",
    "name": "世界级生产事故解剖录",
    "unit": "篇",
    "wide": True,
    "desc": "精选 2012–2025 年间 22 起影响全球且横跨多层基础设施的公开生产事故，按「潜伏脆弱点 → 逐分钟 UTC 全栈时间线 → 跨层级联放大与自锁机理 → 多锚点反事实推演 → 跨层工程治理落点」五步解剖现代基础设施的真实失效规律，并在索引卷提炼 12 类系统性放大器与十二大基础设施域缺陷反查总表。",
    "book": "{n} 篇：22 篇跨层事故解剖 + 1 篇级联分类学与十二域反查总表，另有总览（PM-00）",
    "code": None,
    "meta": [
        (
            "配图",
            "{figs} 张，纯标准库手绘风引擎 <code>tools/sketch_svg.py</code> 确定性生成，CI 字节级校验",
        ),
        (
            "复算脚本",
            "<code>calc/01–22.py</code> 与 <code>tools/arith.py</code>（12 个跨层放大器模型）只用标准库，支持 <code>--json</code> 复算",
        ),
        (
            "来源",
            "只用官方事故复盘、状态页、监管报告与权威第三方观测；示意参数已明标，每篇独立成文",
        ),
    ],
    "btn3": ("级联分类学与十二域反查总表", f"{SITE}/outage-anatomy/23-cascade-taxonomy-index/"),
    "btn4": ("交互游乐场（11 大实验）", f"{SITE}/outage-anatomy/playground/"),
}

DRILLS = {
    "repo": "sre-review-drills",
    "name": "SRE 架构评审与故障推演",
    "unit": "篇",
    "wide": True,
    "desc": "覆盖全部 12 层基础设施的 50 道生产级开放推演题（10 章 × 5 题），不给标准答案，训练在约束冲突下的 5 分钟止血定界、15 分钟信封背面定量取舍与长期架构根治。每题均配三轮递进追问、Pass / Strong / Staff 三档可观察评估标尺、致命反模式与覆盖十二大基础设施域的工程治理落点。",
    "book": "{n} 篇：10 篇专题（共 50 道开放推演）+ 1 篇能力矩阵、60 分钟主持手册与评分校准表，另有总览（DRILL-00）",
    "code": None,
    "meta": [
        (
            "配图",
            "{figs} 张，纯标准库手绘风引擎 <code>tools/sketch_svg.py</code> 确定性生成，CI 字节级校验",
        ),
        (
            "复算脚本",
            "<code>calc/01–10.py</code> 覆盖全书 50 题信封背面算术，<code>tools/arith.py</code> 汇总 12 个高频评审模型，只用标准库",
        ),
        (
            "用途",
            "面向架构评审（ARB）、高级 SRE 面试与团队 60 分钟桌面故障推演；示意场景不冒充未公开企业案例",
        ),
    ],
    "btn3": (
        "50 题矩阵与 60 分钟主持手册",
        f"{SITE}/sre-review-drills/11-rubric-calibration-index/",
    ),
    "btn4": ("交互游乐场（8 大实验）", f"{SITE}/sre-review-drills/playground/"),
}

VERIFY = {
    "repo": "reliability-verification",
    "name": "可靠性形式化验证与故障仿真",
    "unit": "篇",
    "wide": True,
    "desc": "用机器可复现证明补齐单元测试与架构评审的并发盲区：前半卷以 10 套 TLA+ 双配置规约（Buggy 反例 Trace vs Fixed 穷举 0 违背）证明切换、租约 Fencing、脑裂、双写迁移、Saga、配置毒丸、证书轮换、切流互斥与拜占庭多 Agent 仲裁；后半卷以 11 个纯标准库离散事件仿真与实跑手绘相变曲线揭示重试亚稳态、队头阻塞、缓存惊群、HPA 振荡、自适应限流、万卡 ETTR、DST 种子猎雷与防欺骗仲裁相变。",
    "book": "{n} 篇：17 篇可执行验证正文 + 1 篇验证清单与方法选型树，另有总览（VER-00）",
    "code": None,
    "meta": [
        (
            "配图",
            "{figs} 张，内置第 8 种 <code>series_plot</code> 实跑相变曲线图型，<code>tools/sketch_svg.py --check</code> 字节级校验",
        ),
        (
            "可执行验证",
            "<code>labs/tla/run_tlc.py --verify</code>（10 套 TLA+ / 20 个配置 CI 真跑）与 <code>tools/sim.py --verify-all</code>（11 个 DES 仿真）",
        ),
        (
            "边界",
            "有限状态模型检验与离散仿真验证架构不变量与动力学拐点，不替代生产压测与真实混沌演练",
        ),
    ],
    "btn3": (
        "TLA+/DES 验证清单与选型树",
        f"{SITE}/reliability-verification/17-verification-atlas-index/",
    ),
    "btn4": ("交互游乐场（12 大实验）", f"{SITE}/reliability-verification/playground/"),
}

GO_SCROLL = {
    "repo": "go-source-scroll",
    "name": "Go 源码长卷",
    "unit": "篇",
    "wide": True,
    "desc": "从 .go 文件一路讲到工具链：编译前端 SSA、调用约定、逃逸、slice/String/Map、interface/defer/for-range/闭包、GMP 调度、抢占、channel、Mutex、timer、分配器、写屏障、Green Tea 与栈、runtime metrics/pprof/trace、go modules 与 race/fuzz/synctest。每篇以『机制 → 源码 → 演进』三步对齐 Go 1.26.1 一手源码与 release note，配齐 78 起工程界公开事故、6 条单命令探针与 199 张手绘 SVG。",
    "book": "{n} 篇：22 大机制域（每篇 9 张手绘图、3+ 起公开事故、16+ 一手引用）+ 1 篇 GS-00 索引与阅读路径",
    "code": None,
    "meta": [
        (
            "配图",
            "{figs} 张，统一由 <code>sketch-figure</code> 引擎按 spec 确定性生成（7 种手绘图型）",
        ),
        (
            "事实纪律",
            "全部版本号、常量与 issue 编号对照 <code>go1.26.1</code> 源码与 Go 官方 release note 一手复核；7 名独立审计员 100 条 findings 全部裁决回填",
        ),
        (
            "上游底书",
            "接续 draveness《Go 语言设计与实现》与 Changkun Ou《Go 语言原本》主线，未覆盖的 Swiss Table / Green Tea GC / 泛型逃逸 / 模块攻防 / PGO 按官方 proposal 与 release note 续写",
        ),
    ],
    "btn3": (
        "从第 01 篇读起（编译前端）",
        f"{SITE}/go-source-scroll/01-compile-frontend/",
    ),
}

RUST_SCROLL = {
    "repo": "rust-source-scroll",
    "name": "Rust 源码长卷",
    "unit": "篇",
    "wide": True,
    "desc": "从 .rs 源文件一路讲到 MIR、借用检查、编译后机器码与线上排障：所有权与 NLL、生命周期与 variance、Drop 与展开、Edition 2015–2024、Vec/String/slice、HashMap/hashbrown、trait 一致性与单态化、闭包与迭代器、async/await/Pin/Executor、Send/Sync/Mutex/channel、原子内存序、Cell/RefCell/UnsafeCell、TLS、GlobalAlloc、Box/Rc/Arc/Cow、裸指针与布局、MIR/Polonius、Cargo/MVS、宏，以及 Miri（Stacked/Tree Borrows）、LLVM Sanitizer 与火焰图/崩溃诊断。每篇以『机制 → 源码 → 演进』三步对齐 Rust 1.91.1 一手源码与 RFC，配齐 71 起公开事故、6 条单命令探针与 208 张手绘 SVG。",
    "book": "{n} 篇：23 大机制域（每篇 9 张手绘图、3+ 起公开事故、26+ 一手引用）+ 1 篇 RS-00 总览与问题速查",
    "code": None,
    "meta": [
        (
            "配图",
            "{figs} 张，统一由 <code>sketch-figure</code> 引擎按 spec 确定性生成（7 种手绘图型）",
        ),
        (
            "事实纪律",
            "全部源码路径、字段、常量与 RFC/RustSec 编号对照 <code>rustc 1.91.1</code>（<code>ed61e7d7e</code>）一手源码复核；7 名独立审计员 100 条有效 findings 全部裁决回填",
        ),
        (
            "上游底书",
            "接续 sunface《Rust 语言圣经》、The Rustonomicon 与 Rust Async Book 主线，按一手源码与 RFC 补齐 Edition 2024、hashbrown/foldhash、新 Trait Solver、Tokio 1.41–1.54、Futex Mutex、Strict Provenance 与 Polonius",
        ),
    ],
    "btn3": (
        "从第 01 篇读起（所有权与 NLL）",
        f"{SITE}/rust-source-scroll/01-ownership-borrow-nll/",
    ),
}

PYTHON_SCROLL = {
    "repo": "python-source-scroll",
    "name": "Python 源码长卷",
    "unit": "篇",
    "wide": True,
    "desc": "从 .py 源文件一路讲到 PEG 解析、字节码虚拟机与无 GIL 运行时：PyObject 与描述符、int/str/bytes、list/Timsort、紧凑 dict 与 frozendict、PEG/AST/marshal、零开销栈帧与 Tail-Call、PEP 659 特化与 Copy-and-Patch JIT、Vectorcall、生成器与 itertools、asyncio 事件循环、ContextVar/HAMT、元类/ABC/PEP 649、GIL/PEP 703 无 GIL/子解释器、BRC/QSBR/临界区、fork 死锁、永生对象、循环 GC、pymalloc/mimalloc、PEP 810 lazy import、C API/abi3t/PyO3、Wheel/uv 与 PEP 669/Tachyon。每篇以『机制 → 源码 → 演进』三步对齐 CPython 3.15.3 一手源码，配齐 66 起公开事故、6 条单命令探针与 199 张手绘 SVG。",
    "book": "{n} 篇：22 大机制域（每篇 9 张手绘图、3 起公开事故、28+ 一手引用）+ 1 篇 PY-00 总览与问题速查",
    "code": None,
    "meta": [
        (
            "配图",
            "{figs} 张，统一由 <code>sketch-figure</code> 引擎按 spec 确定性生成（7 种手绘图型）",
        ),
        (
            "事实纪律",
            "全部源码路径、字段、常量与 PEP/Issue 编号对照 <code>CPython 3.15.3</code>（<code>3c3c05ec04</code>）一手源码复核；全量独立审计 123 条 findings 全部回填",
        ),
        (
            "上游底书",
            "接续陈儒《Python 源码剖析》、Anthony Shaw《CPython Internals》与 Developer's Guide 主线，按一手源码与 PEP 补齐 PEG、PEP 659/744、PEP 703/BRC/QSBR、mimalloc v2.5.2、PEP 649/803/810/814 与 Tachyon 采样剖析",
        ),
    ],
    "btn3": (
        "从第 01 篇读起（PyObject 与描述符）",
        f"{SITE}/python-source-scroll/01-pyobject-type-descriptor/",
    ),
}

ERLANG_SCROLL = {
    "repo": "erlang-source-scroll",
    "name": "Erlang 源码长卷",
    "unit": "篇",
    "wide": True,
    "desc": "从 .erl 源文件一路讲到 BEAM 虚拟机、ERTS 调度器与 OTP 容错体系：Eterm 标记指针与字面量池、二进制与 refc 二进制泄漏、进程/PCB/邮箱、选择性接收与匹配优化、抢占式 Reduction 调度器与 Dirty Schedulers、工作窃取与亲和性、每进程分代私有 GC、ETS 并发哈希/有序表、原子表与代码热加载、NIF/Port 与调度器阻塞、BeamAsm 原生 JIT、BEAM 寄存器与外部项编码、分布式 Erlang 与全连接网状瓶颈、全局注册/pg、Supervisor 重启风暴、gen_server/gen_statem、Mnesia 脑裂、logger 与系统剖析。每篇以『机制 → 源码 → 演进』三步对齐 Erlang/OTP 29.2 一手源码，配齐 66 起公开事故、6 条单命令探针与 199 张手绘 SVG。",
    "book": "{n} 篇：22 大机制域（每篇 9 张手绘图、3 起公开事故、28+ 一手引用）+ 1 篇 ERL-00 总览与问题速查",
    "code": None,
    "meta": [
        (
            "配图",
            "{figs} 张，统一由 <code>sketch-figure</code> 引擎按 spec 确定性生成（7 种手绘图型）",
        ),
        (
            "事实纪律",
            "全部源码路径、字段、常量与 EEP/Issue 编号对照 <code>Erlang/OTP 29.2</code>（<code>4a11817e5a</code>，ERTS <code>17.1.3</code>）一手源码复核；全量独立审计 53 条 findings 全部回填",
        ),
        (
            "上游底书",
            "接续《The BEAM Book》、Fred Hebert《Erlang in Anger》与 OTP System Documentation 主线，按一手源码与 EEP 补齐 BeamAsm JIT、ERTS 17 调度与锁拆分、新式选择性接收优化与现代观测工具链",
        ),
    ],
    "btn3": (
        "从第 01 篇读起（Eterm 与装箱）",
        f"{SITE}/erlang-source-scroll/01-eterm-tagging-box-atoms/",
    ),
}

JAVA_SCROLL = {
    "repo": "java-source-scroll",
    "name": "Java 源码长卷",
    "unit": "篇",
    "wide": True,
    "desc": "从 .class 文件一路讲到 HotSpot JVM 底层运行时：oop-klass 与 8 字节紧凑对象头（Lilliput）、类加载与 Elastic Metaspace、Compact String 与 HashMap/ConcurrentHashMap、Project Leyden AOT Cache、模板解释器与 invokedynamic、C1/C2 分层编译与 MethodData、Sea-of-Nodes 与逃逸分析、逆优化与 OSR、JMM/volatile/VarHandle、LockStack 与 ObjectMonitorTable、AQS 与 ForkJoinPool、无 Pinning 虚拟线程与 Continuation、TLAB 与 Thread-Local Handshakes、三色标记/卡表/Reference、G1 双卡表与 Mixed GC、分代 ZGC 低 16 位染色指针、分代 Shenandoah 与 GC 选型、DirectByteBuffer/epoll、JNI 与 FFM API、JFR 协作/CPU 采样、NMT 红黑树/cgroup 与 jcmd/async-profiler。每篇以『机制 → 源码 → 演进』三步对齐 OpenJDK 27 一手源码，配齐 66 起公开事故、6 条单命令探针与 199 张手绘 SVG。",
    "book": "{n} 篇：22 大机制域（每篇 9 张手绘图、3 起公开事故、28+ 一手引用）+ 1 篇 JVM-00 总览与问题速查",
    "code": None,
    "meta": [
        (
            "配图",
            "{figs} 张，统一由 <code>sketch-figure</code> 引擎按 spec 确定性生成（7 种手绘图型）",
        ),
        (
            "事实纪律",
            "全部源码路径、字段、Flag 与 JEP/Bug 编号对照 <code>OpenJDK 27</code>（<code>jdk-27.0.1.1-ga</code> / <code>03d8fb0da1</code>）一手源码复核；全量独立审计 75 条 findings 全部回填",
        ),
        (
            "上游底书",
            "接续周志明《深入理解 Java 虚拟机》、Aleksey Shipilëv《JVM Anatomy Quarks》与 OpenJDK JEP 主线，按一手源码补齐 JEP 534 紧凑对象头、Project Leyden、偏向锁移除、JEP 491 无 Pinning 虚拟线程、JEP 522 G1 双卡表、分代 ZGC/Shenandoah 与 FFM/JFR 演进",
        ),
    ],
    "btn3": (
        "从第 01 篇读起（oop-klass 与紧凑对象头）",
        f"{SITE}/java-source-scroll/01-oop-klass-compact-headers/",
    ),
}

LUAJIT_SCROLL = {
    "repo": "luajit-source-scroll",
    "name": "LuaJIT 源码长卷",
    "unit": "篇",
    "wide": True,
    "desc": "从 8 字节 NaN 装箱 TValue 一路讲到 DynASM 汇编解释器、Trace JIT 与 OpenResty 生产运行时：GC64 突破 2 GiB、GCstr 驻留与抗碰撞双层 ARX 哈希、GCtab Brent 混合表、Upvalue 逃逸与协程栈帧、单趟字节码、DynASM 寄存器约定与 Fast Function、Lua/C API 虚拟栈与零开销异常展开、Hotcount 与 Trace Stitching、双向线性 SSA IR/FOLD/LICM、Allocation Sinking 与 Snapshot Side Exit、逆向线性扫描寄存器分配与 MCode 跳距治理、NYI/Blacklist 惩罚、增量三色 GC 与前后向写屏障、lj_alloc 与 GC64 内存治理、FFI CParser/CType/CData、FFI CCall 内联与 Callback 陷阱、OpenResty Worker 单 VM 与阶段钩子、轻线程 Cosocket 连接池、shdict slab 锁与 resty.lrucache、lua-resty-core FFI 与 PCRE2 JIT、openresty/luajit2 与 Kong/APISIX 热路径、jit.v/lj_profile/eBPF 火焰图与排障。每篇以『机制 → 源码 → 演进』三步对齐 LuaJIT 2.1 + OpenResty 一手源码，配齐 66 起公开事故、6 条单命令探针与 199 张手绘 SVG。",
    "book": "{n} 篇：22 大机制域（每篇 9 张手绘图、3 起公开事故、28+ 一手引用）+ 1 篇 LJT-00 总览与问题速查",
    "code": None,
    "meta": [
        (
            "配图",
            "{figs} 张，统一由 <code>sketch-figure</code> 引擎按 spec 确定性生成（7 种手绘图型）",
        ),
        (
            "事实纪律",
            "全部源码路径、字段、常量与 Issue/PR 编号对照 <code>LuaJIT v2.1</code>（<code>b82d612fe6</code>）、<code>openresty/luajit2</code>（<code>v2.1-20261117</code>）与 <code>lua-nginx-module</code>（<code>v0.10.31</code>）一手源码复核；全量独立审计 108 条 findings 全部回填",
        ),
        (
            "上游底书",
            "接续 Mike Pall LuaJIT 设计文档与 Yichun Zhang OpenResty Best Practices 主线，按一手源码补齐 GC64、回移 bitop 字节码、MCode 跳距修复、PCRE2 JIT、182 处 FFI 裸 ABI 与混合态火焰图排障",
        ),
    ],
    "btn3": (
        "从第 01 篇读起（NaN 装箱与 GC64）",
        f"{SITE}/luajit-source-scroll/01-tvalue-nan-tagging-gc64/",
    ),
}

JS_SCROLL = {
    "repo": "js-source-scroll",
    "name": "JavaScript 源码长卷",
    "unit": "篇",
    "wide": True,
    "desc": "从 64 位指针压缩笼、Map 隐藏类、ElementsKind 与 SlicedString/OrderedHashMap 一路讲到 PreParser 与闭包 Context、Ignition 寄存器字节码、IC 单态/多态/超态悬崖、Sparkplug/Maglev/Turboshaft 四级 JIT、去优化与 OSR、1 TiB V8 沙箱、Orinoco 分代并发 GC、Oilpan CppHeap、Promise 微任务、libuv epoll/io_uring 与 uv_work 线程池、Buffer 64 KiB 池与 Undici 8.14、require(esm) 与 Startup Snapshot、Worker Threads/SAB、Node-API/Fast API、WasmGC/8 GiB 陷阱笼与全栈排障。每篇以『机制 → 源码 → 演进』三步对齐 V8 14.6 + Node.js v26.15.1 一手源码，配齐 66 起公开事故、6 条单命令探针与 199 张手绘 SVG。",
    "book": "{n} 篇：22 大机制域（每篇 9 张手绘图、3 起公开事故、25+ 一手引用）+ 1 篇 JS-00 总览与问题速查",
    "code": None,
    "meta": [
        (
            "配图",
            "{figs} 张，统一由 <code>sketch-figure</code> 引擎按 spec 确定性生成（7 种手绘图型）",
        ),
        (
            "事实纪律",
            "全部源码路径、字段、默认常量与 CVE/Issue 编号对照 <code>nodejs/node v26.15.1</code>（<code>941629326e</code>，内置 <code>V8 14.6.202.34</code>、<code>libuv 1.52.1</code>、<code>Undici 8.14.1</code>）一手源码复核，558 条一手引用",
        ),
        (
            "核心纠偏",
            "逐条核对 Node 26 与 V8 14.6 最新常量（<code>Buffer.poolSize</code> 与 <code>highWaterMark</code> 升至 64 KiB、新生代 Scavenger 32 MiB、Wasm 陷阱笼 8 GiB、Turboshaft CFG 与 <code>io_uring</code> 双轨分流）",
        ),
    ],
    "btn3": (
        "从第 01 篇读起（指针标记与压缩笼）",
        f"{SITE}/js-source-scroll/01-tagged-pointers-smi-pointer-compression/",
    ),
}

CPP_SCROLL = {
    "repo": "cpp-source-scroll",
    "name": "C++ 源码长卷",
    "unit": "篇",
    "wide": True,
    "desc": "从 Itanium ABI 对象虚表、值类别与强制拷贝省略、智能指针控制块与 SSO 字符串布局一路讲到两阶段模板查找与 ADL、Concepts 约束包含、constexpr 字节码求值器与 C++20 Modules，再穿透 Clang 前端 AST/Sema、LLVM IR SSA 向量化、UB/TBAA 严格别名与 ld.lld/ThinLTO/PGO/BOLT，深入 PMR/tcmalloc/jemalloc 分配器、零成本 DWARF 异常展开、RTTI 与 ABI 冻结、Happens-Before 原子内存模型、futex 与 C++20 atomic::wait、无栈协程 CoroSplit/HALO 与 C++26 std::execution、Ranges/mdspan/simd，最终落脚到 ASan/HWASan/TSan/MSan/libFuzzer、libc++ Hardening/CFI/PAC/Contracts 与 perf/LBR/eBPF/DWARF5/Minidump 生产排障闭环。每篇以『机制 → 源码 → 演进』三步对齐 LLVM 23.1.8 + GCC 16.2.0 一手源码，配齐 66 起公开记录、6 条单命令探针与 199 张手绘 SVG。",
    "book": "{n} 篇：22 大机制域（每篇 9 张手绘图、3 起公开记录、20+ 一手引用）+ 1 篇 CPP-00 总览与问题速查",
    "code": None,
    "meta": [
        (
            "配图",
            "{figs} 张，统一由 <code>sketch-figure</code> 引擎按 spec 确定性生成（7 种手绘图型）",
        ),
        (
            "事实纪律",
            "全部源码路径、Pass 入口、常量与 Issue/PR 编号对照 <code>llvm/llvm-project llvmorg-23.1.8</code>（<code>8bd1f7f0e7</code>）与 <code>gcc releases/gcc-16.2.0</code>（<code>78d4ac73dd</code>）一手源码复核，446 条一手引用",
        ),
        (
            "标准覆盖",
            "打通 C++20/23 全量特性（Concepts、Modules、Coroutines、Ranges、<code>mdspan</code>、<code>expected</code>）与 C++26 核心支柱（P2300 <code>std::execution</code>、P2900 Contracts、P2795 Erroneous Behavior、P1928 <code>std::simd</code>）及亚百分点生产安全加固",
        ),
    ],
    "btn3": (
        "从第 01 篇读起（对象模型与 Itanium ABI）",
        f"{SITE}/cpp-source-scroll/01-object-model-vtable-itanium-abi/",
    ),
}

DEBUG_LABS = {
    "repo": "sre-debugging-labs",
    "name": "生产故障现场取证与排障实录",
    "unit": "篇",
    "wide": True,
    "desc": "站在深夜值班终端前，以 18 起跨六大基础设施域（Linux 内核、网络边界、语言运行时、存储数据面、云原生控制面、AI/GPU 集群）的典型生产故障现场，训练「30 秒只读保全 → 1 分钟业务止血 → 5–15 分钟假设树证伪 2–3 条干扰假线索 → 跨层定量取证闭环」的一线排障肌肉记忆。",
    "book": "{n} 篇：18 篇六大故障域现场取证实战 + 1 篇症状反查总表与命令矩阵，另有总览（DBG-00）",
    "code": None,
    "meta": [
        (
            "配图",
            "{figs} 张，基于 <code>sketch-figure v0.2.0</code>（XML 文本碰撞检查 + <code>series_plot</code> 实跑波形）确定性生成",
        ),
        (
            "取证引擎",
            "<code>tools/forensics.py --verify-all</code>（纯标准库，18 个场景字节级可复现终端快照）+ <code>labs/</code> 10 套本地可运行故障沙箱（6 套零 Docker 本机直跑 + 4 套 Docker/kind，附 Codespaces Devcontainer，<code>labs/verify_all.sh</code> 一键验证）",
        ),
        (
            "边界",
            "全书 18 案为按真实生产机理脱敏合成的【示意】现场，不涉及具体企业线上数据，每篇自成独立排查闭环",
        ),
    ],
    "btn3": (
        "18 案症状反查与命令矩阵",
        f"{SITE}/sre-debugging-labs/19-forensics-symptom-atlas/",
    ),
    "btn4": ("交互游乐场（8 大实验）", f"{SITE}/sre-debugging-labs/playground/"),
}

SRE_EXT_BOOKS = [DIST, OUTAGE, DRILLS, VERIFY, DEBUG_LABS]

LANG_BOOKS = [
    GO_SCROLL,
    RUST_SCROLL,
    PYTHON_SCROLL,
    ERLANG_SCROLL,
    JAVA_SCROLL,
    LUAJIT_SCROLL,
    JS_SCROLL,
    CPP_SCROLL,
]


def chapters(s):
    """Return [(path, number, stage, title)] parsed from the chapter headings.

    zero-to-*: book/NN-*.md with "PREFIX-NN｜stage｜title" (path is relative to book/).
    folders:   <folder>/NN-*.md with "part NN｜title" (stage is the folder's name).
    """
    rows = []
    if "folders" in s:
        for folder, stage in s["folders"]:
            for md in sorted((ROOT / s["repo"] / folder).glob("[0-9]*.md")):
                head = md.read_text(encoding="utf-8").splitlines()[0].lstrip("# ").strip()
                title = head.split("｜", 1)[1].split("：")[0]
                rows.append((f"{folder}/{md.stem}", md.stem.split("-")[0], stage, title))
        return rows
    for md in sorted((ROOT / s["repo"] / "book").glob("[0-9]*.md")):
        head = md.read_text(encoding="utf-8").splitlines()[0].lstrip("# ").strip()
        parts = head.split("｜")
        if len(parts) != 3:
            raise ValueError(f"unexpected heading in {md}: {head!r}")
        title = parts[2] + ("（待写）" if PLANNED in md.read_text(encoding="utf-8") else "")
        rows.append((md.stem, md.stem.split("-")[0], parts[1], title))
    return rows


def stages(rows):
    seen = []
    for _, _, stage, _ in rows:
        if stage not in seen:
            seen.append(stage)
    return seen


def series_card(s, *, allow_wide=False):
    repo = s["repo"]
    site = f"{SITE}/{repo}/"
    rows = chapters(s)
    notebooks = {p.stem for p in (ROOT / repo / "colab").glob("*.ipynb")}
    code_dirs = [p for p in (ROOT / repo).glob("[0-9]*") if p.is_dir()]
    if "code" in s and s["code"] is None:
        code = None
    elif "code" in s:
        code = s["code"].format(
            ex=len(list((ROOT / repo).glob("[0-9]*/ex*.py"))),
            nb=len(notebooks),
            labs=len([p for p in (ROOT / repo / "labs").glob("*-*") if (p / "run.sh").is_file()]),
        )
    else:
        code = f"{len(code_dirs)} 个章节目录，{len(notebooks)} 个 Colab notebook"
    book = s.get("book", "{n} 章").format(n=len(rows))
    figs = len(list((ROOT / repo / "book" / "assets").glob("*/*.*")))
    extra = [(k, v.format(figs=figs)) for k, v in s["meta"]]
    meta = [("书稿", book), *([("配套代码", code)] if code else []), *extra]
    meta_html = "".join(f"<li><span>{k}</span><span>{v}</span></li>" for k, v in meta)
    btn3_label, btn3_href = s.get(
        "btn3", ("在 Colab 打开第 2 章", f"{COLAB}/{repo}/blob/main/colab/02-ledger.ipynb")
    )
    btn4 = s.get("btn4")  # optional fourth button, e.g. the hand-drawn playground
    btn4_html = f'\n          <a class="btn" href="{btn4[1]}">{btn4[0]}</a>' if btn4 else ""
    wide = " wide" if (allow_wide and s.get("wide")) else ""
    items = []
    for stem, no, stage, title in rows:
        link = f'<a href="{site}{stem}/">{escape(title)}</a>'
        colab = (
            f'<a class="colab" href="{COLAB}/{repo}/blob/main/colab/{stem}.ipynb">Colab</a>'
            if stem in notebooks
            else ""
        )
        items.append(
            f'<li><span class="no">{no}</span><span class="stage">{escape(stage)}</span>'
            f'<span class="t">{link}</span>{colab}</li>'
        )
    tags = "".join(f"<li>{escape(t)}</li>" for t in stages(rows))
    return f"""
      <article class="card series{wide}">
        <h3><a href="{GH}/{repo}">{repo}</a> <small>{s["name"]}</small></h3>
        <p class="desc">{s["desc"]}</p>
        <ul class="tags">{tags}</ul>
        <ul class="meta">{meta_html}</ul>
        <div class="btns">
          <a class="btn primary" href="{site}">在线阅读</a>
          <a class="btn" href="{GH}/{repo}">{"配套代码" if code else "GitHub"}</a>
          <a class="btn" href="{btn3_href}">{btn3_label}</a>{btn4_html}
        </div>
        <details>
          <summary>章节目录（{len(rows)} 章）</summary>
          <ol class="chapters">
            {"".join(items)}
          </ol>
        </details>
      </article>"""


def shelf():
    """Compact links to every online edition, listed in page order."""
    items = []
    for s in [*SERIES, *SRE_BOOKS, *SRE_EXT_BOOKS, *LANG_BOOKS, NGINX]:
        n = len(chapters(s))
        unit = s.get("unit", "章")
        items.append(
            f'<li><a href="{SITE}/{s["repo"]}/"><span class="name">{s["name"]}</span>'
            f'<span class="repo">{s["repo"]}</span><span class="count">{n} {unit}</span></a></li>'
        )
    return "".join(items)


def totals():
    book = sum(len(chapters(s)) for s in [*SERIES, *SRE_BOOKS, *SRE_EXT_BOOKS, *LANG_BOOKS, NGINX])
    nb = sum(len(list((ROOT / s["repo"] / "colab").glob("*.ipynb"))) for s in SERIES)
    return len(SERIES), book, nb


SKIP_H2 = frozenset(
    {
        "核心结论",
        "延伸阅读",
        "已知局限与修订记录",
        "参考文献",
        "反模式与边界",
        "反模式、边界与 Runbook",
    }
)
CH_PREFIX_RE = re.compile(r"^第\s*\d+\s*章\s*[·・：:]\s*")


def extract_h2(md_text, limit=10):
    """Extract concise H2 headings from a Markdown chapter for client-side search."""
    out = []
    for line in md_text.splitlines():
        if not line.startswith("## "):
            continue
        raw = line[3:].strip()
        if raw in SKIP_H2 or raw.startswith("已知局限"):
            continue
        cleaned = CH_PREFIX_RE.sub("", raw)
        if cleaned and cleaned not in out:
            out.append(cleaned)
        if len(out) >= limit:
            break
    return out


def build_sre_search_index():
    """Build deterministic cross-book search JSON covering all 17 SRE repos, playgrounds, labs."""
    entries = []
    for group_label, books in (("正传", SRE_BOOKS), ("编外", SRE_EXT_BOOKS)):
        for s in books:
            repo = s["repo"]
            book_name = s["name"]
            site = f"{SITE}/{repo}/"
            book_dir = ROOT / repo / "book"
            for md in sorted(book_dir.glob("[0-9]*.md")):
                text = md.read_text(encoding="utf-8")
                head = text.splitlines()[0].lstrip("# ").strip()
                parts = head.split("｜")
                if len(parts) != 3:
                    continue
                entries.append(
                    {
                        "k": "c",
                        "g": group_label,
                        "r": repo,
                        "b": book_name,
                        "id": parts[0].strip(),
                        "st": parts[1].strip(),
                        "t": parts[2].strip(),
                        "u": f"{site}{md.stem}/",
                        "h": extract_h2(text),
                    }
                )
            btn4 = s.get("btn4")
            if btn4 and "/playground/" in btn4[1]:
                entries.append(
                    {
                        "k": "p",
                        "g": "实验场",
                        "r": repo,
                        "b": book_name,
                        "id": "PLAY",
                        "st": "交互游乐场",
                        "t": f"{book_name} · {btn4[0]}",
                        "u": btn4[1],
                        "h": [repo, "浏览器交互实验", "零后端游乐场"],
                    }
                )

    labs_dir = ROOT / "sre-debugging-labs" / "labs"
    if labs_dir.is_dir():
        for lab in sorted(labs_dir.iterdir()):
            readme = lab / "README.md"
            if not (lab.is_dir() and readme.is_file() and (lab / "run.sh").is_file()):
                continue
            first = readme.read_text(encoding="utf-8").splitlines()[0].lstrip("# ").strip()
            entries.append(
                {
                    "k": "s",
                    "g": "故障沙箱",
                    "r": "sre-debugging-labs",
                    "b": "可运行故障沙箱",
                    "id": f"LAB-{lab.name[:2]}",
                    "st": "终端沙箱",
                    "t": first,
                    "u": f"{GH}/sre-debugging-labs/tree/main/labs/{lab.name}",
                    "h": [lab.name, "可运行故障复现", "verify.sh"],
                }
            )

    tpl_docs = ROOT / "sre-runbook" / "templates" / "docs"
    if tpl_docs.is_dir():
        for md in sorted(tpl_docs.glob("*.md")):
            first = md.read_text(encoding="utf-8").splitlines()[0].lstrip("# ").strip()
            entries.append(
                {
                    "k": "t",
                    "g": "工程模板",
                    "r": "sre-runbook",
                    "b": "SRE 工程模板包",
                    "id": "TPL",
                    "st": "文档模板",
                    "t": first,
                    "u": f"{GH}/sre-runbook/blob/main/templates/docs/{md.name}",
                    "h": [md.stem, "模板", "PRR", "SLO", "复盘", "演练"],
                }
            )

    radar_dir = ROOT / "sre-runbook" / "radar"
    if radar_dir.is_dir():
        for md in sorted(radar_dir.glob("20[0-9][0-9]-*.md")):
            text = md.read_text(encoding="utf-8")
            first = text.splitlines()[0].lstrip("# ").strip()
            parts = first.split("｜", 1)
            rid = parts[0].strip() if len(parts) == 2 else "RADAR"
            rtitle = parts[1].strip() if len(parts) == 2 else first
            entries.append(
                {
                    "k": "r",
                    "g": "前沿观测",
                    "r": "sre-runbook",
                    "b": "SRE 前沿观测站",
                    "id": rid,
                    "st": "前沿追踪",
                    "t": rtitle,
                    "u": f"{GH}/sre-runbook/blob/main/radar/{md.name}",
                    "h": extract_h2(text, limit=6),
                }
            )

    return json.dumps(entries, ensure_ascii=False, separators=(",", ":")) + "\n"


LLM_GROUP_BY_REPO = {
    "llm-atlas": "总纲长文",
    "zero-to-llm": "四笔账入门",
    "zero-to-vllm": "推理引擎",
    "zero-to-sglang": "推理引擎",
    "zero-to-llama": "推理引擎",
    "zero-to-gpu": "GPU与训练",
    "zero-to-rl": "后训练与Agent",
    "zero-to-agent": "后训练与Agent",
}


def build_llm_search_index():
    """Build deterministic cross-book search JSON covering all 8 LLM repos and Colabs."""
    entries = []
    for s in SERIES:
        repo = s["repo"]
        book_name = s["name"]
        group_label = LLM_GROUP_BY_REPO[repo]
        site = f"{SITE}/{repo}/"
        book_dir = ROOT / repo / "book"
        notebooks = {p.stem for p in (ROOT / repo / "colab").glob("*.ipynb")}
        for md in sorted(book_dir.glob("[0-9]*.md")):
            text = md.read_text(encoding="utf-8")
            head = text.splitlines()[0].lstrip("# ").strip()
            parts = head.split("｜")
            if len(parts) != 3:
                continue
            item = {
                "k": "c",
                "g": group_label,
                "r": repo,
                "b": book_name,
                "id": parts[0].strip(),
                "st": parts[1].strip(),
                "t": parts[2].strip(),
                "u": f"{site}{md.stem}/",
                "h": extract_h2(text),
            }
            if md.stem in notebooks:
                item["c"] = f"{COLAB}/{repo}/blob/main/colab/{md.stem}.ipynb"
            entries.append(item)
    return json.dumps(entries, ensure_ascii=False, separators=(",", ":")) + "\n"


LANG_GROUP_BY_REPO = {
    "go-source-scroll": "Go",
    "rust-source-scroll": "Rust",
    "python-source-scroll": "Python",
    "erlang-source-scroll": "Erlang",
    "java-source-scroll": "Java",
    "luajit-source-scroll": "LuaJIT",
    "js-source-scroll": "JavaScript",
    "cpp-source-scroll": "C++",
    "nginx-devops": "nginx",
}


def build_lang_search_index():
    """Build deterministic cross-book search JSON covering 8 language scrolls and nginx-devops."""
    entries = []
    for s in LANG_BOOKS:
        repo = s["repo"]
        book_name = s["name"]
        group_label = LANG_GROUP_BY_REPO[repo]
        site = f"{SITE}/{repo}/"
        book_dir = ROOT / repo / "book"
        for md in sorted(book_dir.glob("[0-9]*.md")):
            text = md.read_text(encoding="utf-8")
            head = text.splitlines()[0].lstrip("# ").strip()
            parts = head.split("｜")
            if len(parts) != 3:
                continue
            entries.append(
                {
                    "k": "c",
                    "g": group_label,
                    "r": repo,
                    "b": book_name,
                    "id": parts[0].strip(),
                    "st": parts[1].strip(),
                    "t": parts[2].strip(),
                    "u": f"{site}{md.stem}/",
                    "h": extract_h2(text),
                }
            )
    nginx_repo = NGINX["repo"]
    nginx_site = f"{SITE}/{nginx_repo}/"
    for folder, stage in NGINX["folders"]:
        for md in sorted((ROOT / nginx_repo / folder).glob("[0-9]*.md")):
            text = md.read_text(encoding="utf-8")
            head = text.splitlines()[0].lstrip("# ").strip()
            if "｜" in head:
                prefix, rest = head.split("｜", 1)
                ch_id = prefix.strip()
                title = rest.split("：")[0].strip()
            else:
                ch_id = f"{stage} {md.stem.split('-')[0]}"
                title = head
            entries.append(
                {
                    "k": "c",
                    "g": LANG_GROUP_BY_REPO[nginx_repo],
                    "r": nginx_repo,
                    "b": NGINX["name"],
                    "id": ch_id,
                    "st": stage,
                    "t": title,
                    "u": f"{nginx_site}{folder}/{md.stem}/",
                    "h": extract_h2(text),
                }
            )
    return json.dumps(entries, ensure_ascii=False, separators=(",", ":")) + "\n"


def _render(tpl_name, ctx):
    html = (TOOLS / tpl_name).read_text(encoding="utf-8")
    for k, v in ctx.items():
        html = html.replace("{{" + k + "}}", v)
    return html


def main():
    global ROOT
    args = sys.argv[1:]
    all_books = [*SERIES, *SRE_BOOKS, *SRE_EXT_BOOKS, *LANG_BOOKS, NGINX]
    if args == ["--repos"]:
        print(" ".join(s["repo"] for s in all_books))
        return
    check = "--check" in args
    paths = [a for a in args if a != "--check"]
    if len(paths) != 1 or paths[0].startswith("-"):
        sys.exit(__doc__)
    ROOT = Path(paths[0]).resolve()
    n, book, nb = totals()
    llm_total = sum(len(chapters(s)) for s in SERIES)
    sre_total = sum(len(chapters(s)) for s in SRE_BOOKS)
    sre_ext_total = sum(len(chapters(s)) for s in SRE_EXT_BOOKS)
    lang_total = sum(len(chapters(s)) for s in LANG_BOOKS)
    nginx_total = len(chapters(NGINX))
    ctx = {
        "ALL_SERIES_TOTAL": str(len(all_books)),
        "SERIES_TOTAL": str(n),
        "LLM_BOOK_TOTAL": str(llm_total),
        "BOOK_TOTAL": str(book),
        "NB_TOTAL": str(nb),
        "SHELF": shelf(),
        "SERIES_CARDS": "".join(series_card(s) for s in SERIES),
        "SRE_CARDS": "".join(series_card(s) for s in SRE_BOOKS),
        "SRE_SERIES_TOTAL": str(len(SRE_BOOKS)),
        "SRE_BOOK_TOTAL": str(sre_total),
        "SRE_EXT_CARDS": "".join(series_card(s) for s in SRE_EXT_BOOKS),
        "SRE_EXT_SERIES_TOTAL": str(len(SRE_EXT_BOOKS)),
        "SRE_EXT_BOOK_TOTAL": str(sre_ext_total),
        "SRE_ALL_TOTAL": str(sre_total + sre_ext_total),
        "LANG_CARDS": "".join(series_card(s) for s in LANG_BOOKS),
        "LANG_SERIES_TOTAL": str(len(LANG_BOOKS)),
        "LANG_BOOK_TOTAL": str(lang_total),
        "LANG_NGINX_SERIES_TOTAL": str(len(LANG_BOOKS) + 1),
        "LANG_NGINX_BOOK_TOTAL": str(lang_total + nginx_total),
        "NGINX_CARD": series_card(NGINX, allow_wide=True),
        "ATLAS_TOTAL": str(len(chapters(ATLAS))),
    }
    pages = [
        ("index.html", "index.tpl.html"),
        ("sre.html", "sre.tpl.html"),
        ("llm.html", "llm.tpl.html"),
        ("lang.html", "lang.tpl.html"),
    ]
    generated = [(name, _render(tpl_name, ctx)) for name, tpl_name in pages]
    generated.append(("assets/sre-search-index.json", build_sre_search_index()))
    generated.append(("assets/llm-search-index.json", build_llm_search_index()))
    generated.append(("assets/lang-search-index.json", build_lang_search_index()))
    stale = []
    for name, content in generated:
        out = OUT / name
        out.parent.mkdir(parents=True, exist_ok=True)
        if check:
            old = out.read_text(encoding="utf-8") if out.is_file() else ""
            if old != content:
                diff = difflib.unified_diff(
                    old.splitlines(), content.splitlines(), name, "generated", lineterm="", n=0
                )
                print("\n".join(line[:300] for line in diff))
                stale.append(name)
        else:
            out.write_text(content, encoding="utf-8")
    if check:
        if stale:
            sys.exit(f"{', '.join(stale)} stale: run python3 tools/build.py <dir> and commit")
        print(f"{len(generated)} outputs up to date: {book} chapters, {nb} notebooks")
        return
    print(f"{len(generated)} outputs written: {book} chapters, {nb} notebooks")


if __name__ == "__main__":
    main()
