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
        "code": "{ex} 段可运行代码，<code>tools/verify.py</code> 逐段运行并和正文贴出的输出逐字核对",
        "meta": [
            (
                "运行环境",
                "只要 CPU；Python ≥ 3.10，部分篇要 PyTorch CPU 版，其余只要 NumPy 或标准库",
            ),
            ("注意", "后半部分案例里的准确率、时延、成本读数是示意，不是实测，正文已标明"),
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
                "<code>sim_*.py</code> 在 CPU 上跑（Python ≥ 3.10 + numpy）；<code>*.cu</code> 和 <code>gpu_*.py</code> 要 GPU",
            ),
        ],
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
    "desc": "可靠性工作分四步：写下目标（SLO、RTO/RPO），按对的口径和粒度量出现状，算出差距，用闭环收回来。地基层讲 SLO 算术、故障域、排障、告警、事故和变更，韧性层讲容灾、多活、切流、数据面和演练，云原生层讲控制器、网格、IaC 和云事故，AI 时代讲 GPU 集群、AIOps 到 Agent、可执行 Runbook、持续运营闭环与大规模组织演进。每篇以一份能照做的清单结尾。",
    "book": "{n} 篇：28 篇正文 + 2 篇索引卷（清单总表与公开事故案例库、可靠性算术速查），另有总览",
    "code": None,
    "meta": [
        ("配图", "{figs} 张，从 spec 生成，SVG 提交在仓库里"),
        (
            "来源",
            "只用公开资料：书、论文、标准文档和各家公开的事故报告；算例可复算，示意数字已标明",
        ),
        ("复算脚本", "<code>tools/arith.py</code> 只用标准库，书里的算例由单测逐个断言"),
    ],
    "btn3": ("清单总表与案例库", f"{SITE}/sre-runbook/27-runbook-index/"),
}

NET = {
    "repo": "sre-network",
    "name": "SRE-Network",
    "unit": "篇",
    "wide": True,
    "desc": "面向 SRE 的网络工程体系：贯穿连通与寻址、容量与排队、故障域与收敛、可观测与护栏四个维度。基础层讲二三层与 MTU、路由与 ECMP、TCP 拥塞、UDP/QUIC/DNS/TLS 和 Linux 内核协议栈，数据中心层讲 Clos 拓扑、eBGP+BFD、VXLAN/EVPN/DPU 与微突发，多数据中心层讲海陆光缆与 SRv6、公网 BGP/Anycast/GSLB、异地多活和 DDoS 防护，云原生层讲 CNI、Service 到 eBPF、Gateway/Ambient Mesh 与网络策略，AI 基础设施层讲集合通信、RDMA/RoCEv2/PFC 水线与万卡集群慢节点治理。每篇附排障清单。",
    "book": "{n} 篇：20 篇正文 + 2 篇索引卷（排障清单总表与 18 起公开网络事故、网络工程算术速查），另有总览（NET-00）",
    "code": None,
    "meta": [
        ("配图", "{figs} 张，从 spec 生成，SVG 提交在仓库里"),
        (
            "来源",
            "只用公开来源：IETF RFC、IEEE / IBTA / UEC 标准、SIGCOMM / NSDI 论文与公开故障报告",
        ),
        (
            "复算脚本",
            "<code>tools/arith.py</code> 覆盖 BDP、微突发、ECMP 碰撞、PFC 水线与集合通信耗时，只用标准库",
        ),
    ],
    "btn3": ("排障总表与事故库", f"{SITE}/sre-network/21-runbook-outage-index/"),
}

SYS = {
    "repo": "sre-system",
    "name": "SRE-System",
    "unit": "篇",
    "wide": True,
    "desc": "面向 SRE 的系统工程体系：贯穿执行与调度、地址与容量、持久化与吞吐、隔离与护栏四个维度。单机内核层讲 CPU 流水线与伪共享/MCE、CFS 到 EEVDF 调度与 D 状态、虚拟内存/TLB/THP/OOM、VFS/脏页墙/io_uring/NVMe 与锁/eBPF 剖析，硬件与虚拟化层讲 NUMA/PCIe/IOMMU/CXL、KVM/EPT 双层页表与热迁移、Virtio/VFIO/DPU 和启动/kpatch/kdump，容器运行时层讲 Namespace、cgroups v2/PSI、OverlayFS/按需拉取/PLEG 与微虚机沙箱，集群与混部层讲拓扑调度、WorkingSet 驱逐、RDT/sched_ext 混部与云原生存储，AI 系统层讲 HGX/NVL72 节点与锁页内存、GDS 与秒级 Checkpoint、DRA/Xid/降频与静默损坏巡检。",
    "book": "{n} 篇：20 篇正文 + 2 篇索引卷（系统排障总表与案例库、系统工程算术速查），另有总览（SYS-00）",
    "code": None,
    "meta": [
        ("配图", "{figs} 张，从 spec 生成，SVG 提交在仓库里"),
        (
            "来源",
            "只用公开来源：硬件与总线规范、SOSP / OSDI / EuroSys / FAST 论文、Linux / K8s 文档与公开故障复盘",
        ),
        (
            "复算脚本",
            "<code>tools/arith.py</code> 覆盖扩展律、CFS 节流、页表与脏页墙、NVMe 写放大、EPT 与 Checkpoint 算术，只用标准库",
        ),
    ],
    "btn3": ("排障总表与案例库", f"{SITE}/sre-system/21-system-runbook-index/"),
}

DATA = {
    "repo": "sre-data",
    "name": "SRE-Data",
    "unit": "篇",
    "wide": True,
    "desc": "面向 SRE 的数据与存储工程体系：贯穿持久与事务、复制与共识、吞吐与放大、分片与恢复四个维度。存储引擎层讲 B+Tree/LSM/WAL、MVCC 与死锁、Compaction 写放大与停顿、连接池/慢查询雪崩与静默损坏/PITR，共识与协调层讲 Raft/Paxos 法定人数、时钟漂移与 Fencing Token、etcd/ZooKeeper 控制面与 2PC/Saga/Outbox，数据库与多活层讲 MySQL/PG 高可用切换、分片与 Online DDL、分布式 SQL 与异地多活对账，缓存与流存储层讲 Redis 异常、缓存一致性、Kafka/Pulsar 流存储与列存/检索，AI 数据底座与数据密集型扩展层讲对象存储 EC、Lakehouse、向量库、数据流衍生与端到端正确性（含 DDIA 专题）。",
    "book": "{n} 篇：22 篇正文 + 2 篇索引卷（数据排障总表与案例库、数据与存储算术速查），另有总览（DATA-00）",
    "code": None,
    "meta": [
        ("配图", "{figs} 张，从 spec 生成，SVG 提交在仓库里"),
        (
            "来源",
            "只用公开来源：数据库与存储论文（SIGMOD / VLDB / OSDI / FAST）、官方文档与公开故障复盘",
        ),
        (
            "复算脚本",
            "<code>tools/arith.py</code> 覆盖 RUM 写放大、连接池排队、法定人数容错、复制延迟、缓存击穿与对象存储 EC，只用标准库",
        ),
    ],
    "btn3": ("排障总表与案例库", f"{SITE}/sre-data/21-data-runbook-index/"),
}

SEC = {
    "repo": "sre-security",
    "name": "SRE-Security",
    "unit": "篇",
    "wide": True,
    "desc": "面向 SRE 的安全与零信任工程体系：贯穿信任根与身份、最小权限与隔离、供应链与变更可信、检测响应与防自锁四个维度。密码与证书层讲对称/非对称与随机数原语、TLS 1.3/mTLS 握手、PKI/吊销、证书轮换雪崩与 KMS/HSM 信封加密，身份与机密层讲 OIDC/JWKS、SPIFFE/SPIRE 零信任、IAM/RBAC 策略爆炸半径与 Vault 动态凭据高可用，主机与内核层讲 Linux Capabilities、SELinux/AppArmor/Seccomp、eBPF 运行时检测与 SSH 证书审计，云原生与供应链层讲 K8s 控制面安全、准入 Webhook 防自锁、SLSA/Sigstore 供应链与边缘 WAF 防护，AI 安全与韧性层讲机密计算 GPU、模型权重防投毒与 Agent 沙箱护栏。",
    "book": "{n} 篇：20 篇正文 + 2 篇索引卷（安全排障总表与案例库、安全工程算术速查），另有总览（SEC-00）",
    "code": None,
    "meta": [
        ("配图", "{figs} 张，从 spec 生成，SVG 提交在仓库里"),
        (
            "来源",
            "只用公开来源：NIST / IETF RFC 标准、USENIX Security / IEEE S&P / CCS 论文、CNCF / Linux 文档与公开安全事件报告",
        ),
        (
            "复算脚本",
            "<code>tools/arith.py</code> 覆盖密码熵与生日界、TLS 握手开销、证书轮换窗口、JWKS 击穿、KMS 信封降频与 Webhook 级联可用性，只用标准库",
        ),
    ],
    "btn3": ("排障总表与案例库", f"{SITE}/sre-security/21-security-runbook-index/"),
}

OBS = {
    "repo": "sre-observability",
    "name": "SRE-Observability",
    "unit": "篇",
    "wide": True,
    "desc": "面向 SRE 的可观测性工程体系：贯穿信号保真与口径、采集背压与隔离、高基数与存储引擎、信噪比与单位成本四个维度。信号与采集层讲直方图与聚合数学、OTel SDK 上下文传播、Collector 背压管道、eBPF 零侵入采集与监控元平面高可用，时序与高基数层讲 Gorilla/XOR 块引擎、高基数内存爆炸、分布式 TSDB 与 PromQL 多窗口燃烧率，日志与链路层讲结构化日志治理、列存日志引擎、头尾采样链路追踪与黑盒拨测/RUM，持续剖析与关联层讲 eBPF 持续剖析火焰图、Exemplar 三信号关联、变更感知定界与看板认知负荷，AI 遥测与成本层讲 GPU/RDMA 硬件遥测、LLM/Agent 追踪与可观测性 FinOps。",
    "book": "{n} 篇：20 篇正文 + 2 篇索引卷（可观测性排障总表与案例库、可观测性算术速查），另有总览（OBS-00）",
    "code": None,
    "meta": [
        ("配图", "{figs} 张，从 spec 生成，SVG 提交在仓库里"),
        (
            "来源",
            "只用公开来源：W3C / OpenTelemetry 规范、VLDB / SIGMOD / OSDI / NSDI 论文、开源引擎文档与公开故障复盘",
        ),
        (
            "复算脚本",
            "<code>tools/arith.py</code> 覆盖直方图桶误差、Little 定律队列缓冲、高基数序列膨胀、尾部采样留存、多窗口燃烧率与监控单位成本，只用标准库",
        ),
    ],
    "btn3": ("排障总表与案例库", f"{SITE}/sre-observability/21-observability-runbook-index/"),
}

CTL = {
    "repo": "sre-control",
    "name": "SRE-Control",
    "unit": "篇",
    "wide": True,
    "desc": "面向 SRE 的运行时控制工程：把限流、弃载、重试、熔断、扩缩、发布和切流都当成「传感、控制器、执行器」组成的反馈回路来读，贯穿信号与时延、增益与稳定、执行与爆炸半径、护栏与回退四个维度。控制论底座讲反馈回路、排队论约束、亚稳态故障与控制器振荡，过载与准入讲自适应并发限制、弃载、重试预算与 deadline 透传、熔断与异常摘除，伸缩与编排讲 HPA/KEDA 扩缩环、预测式扩缩、K8s 控制面过载与 reconcile 爆炸半径，变更控制讲配置秒级推送、渐进发布、金丝雀的序贯检验与功能开关，算力与流量护栏讲功率封顶、GPU 功耗墙与慢节点放大、训练作业弹性与检查点间隔，以及全局切流。",
    "book": "{n} 篇：20 篇正文 + 2 篇索引卷（控制面 Runbook 总表与控制器失效案例库、控制工程算术速查），另有总览（CTL-00）",
    "code": None,
    "meta": [
        ("配图", "{figs} 张，从 spec 生成，SVG 提交在仓库里"),
        (
            "来源",
            "只用公开来源：IETF RFC、学术论文、开源项目文档与源码和公开事故复盘",
        ),
        (
            "复算脚本",
            "<code>tools/arith.py</code> 覆盖利特尔定律与排队尾延迟、重试放大与重试预算、HPA 期望副本、金丝雀样本量与 SPRT、功率封顶，只用标准库",
        ),
    ],
    "btn3": ("Runbook 总表与案例库", f"{SITE}/sre-control/21-control-runbook-index/"),
}

FAC = {
    "repo": "sre-facility",
    "name": "SRE-Facility",
    "unit": "篇",
    "wide": True,
    "desc": "面向 SRE 的数据中心设施与硬件机群工程：软件层的多副本和跨区切流都默认底下的物理故障域彼此独立，这本书讲这个假设在哪里成立、在哪里被打破，贯穿电力连续性、热余量、物理故障域、硬件可靠性四个维度。供电层讲供电链冗余拓扑、UPS 与柴发、机柜功率预算与 Tier 可用性算术，制冷层讲气流组织、冷机与热浪、液冷和失冷后的热时间常数，灾害与故障域层讲火灾、外部灾害与选址、物理故障域与设施运维失误，硬件机群层讲故障率口径、老化验收、RMA 与备件池、固件与 BMC，AI 设施层讲百千瓦 GPU 机柜供配电与风液散热、GPU 机群硬件故障统计与分域备机、电力容量与供应链、能效与碳强度。",
    "book": "{n} 篇：20 篇正文 + 2 篇索引卷（设施 Runbook 总表与公开设施事故案例库、设施工程算术速查），另有总览（FAC-00）",
    "code": None,
    "meta": [
        ("配图", "{figs} 张，从 spec 生成，SVG 提交在仓库里"),
        (
            "来源",
            "只用公开来源：Uptime Institute / ASHRAE / IEC / NFPA / NERC 标准与报告、会议论文、厂商公告和公开事故复盘",
        ),
        (
            "复算脚本",
            "<code>tools/arith.py</code> 覆盖冗余失去一路后的负载率、柴发切换时序、组合可用性、失冷升温、故障率与备件池，只用标准库",
        ),
    ],
    "btn3": ("Runbook 总表与案例库", f"{SITE}/sre-facility/21-facility-runbook-index/"),
}

AI = {
    "repo": "sre-ai-infra",
    "name": "SRE-AI Infra",
    "unit": "篇",
    "wide": True,
    "desc": "面向 SRE 的 AI 基础设施工程体系：贯穿算力与拓扑、时延与显存、正确性与韧性、效能与经济性四个维度。算力池化与调度层讲 GPU 虚拟化/MIG/MPS 与整机碎片、Gang Scheduling 与多租户配额、NVLink/Rail 拓扑感知与潮汐混部，大规模训练层讲 NCCL 容错、慢卡与静默数据损坏（SDC）、Young-Daly 检查点 ETTR 与后训练数据供给，在线推理层讲 Continuous Batching 与显存动力学、Prefill/Decode 分离、Prefix-Aware 路由与权重冷启动扩缩，模型网关层讲流式 SLO 与 Token 限流、多模型容灾、量化漂移门禁与语义缓存/文法约束，Agent 与经济性层讲多模态推理、Agent 防失控、AI FinOps 单位经济学与多区域容灾。",
    "book": "{n} 篇：25 篇正文 + 2 篇索引卷（AI 基础设施 Runbook 总表与公开事故案例库、可靠性算术速查），另有总览（AI-00）",
    "code": None,
    "meta": [
        ("配图", "{figs} 张，从 spec 生成，SVG 提交在仓库里"),
        (
            "来源",
            "只用公开来源：OSDI / SOSP / NSDI / MLSys 等顶会论文、vLLM / SGLang / Kueue 等开源源码与文档和公开事故复盘",
        ),
        (
            "复算脚本",
            "<code>tools/arith.py</code> 与 <code>calc/01–20.py</code> 覆盖整机碎片、ETTR、KV 显存、PD 配比与单位 Token 成本，只用标准库",
        ),
    ],
    "btn3": ("Runbook 总表与案例库", f"{SITE}/sre-ai-infra/21-ai-runbook-index/"),
}

RT = {
    "repo": "sre-runtime",
    "name": "SRE-Runtime",
    "unit": "篇",
    "wide": True,
    "desc": "面向 SRE 的应用运行时与服务可靠性工程体系：聚焦线上服务进程本身，从机制、失效模式、度量口径与可复算算术展开。内存与回收层讲 JVM、Go、Python/Node.js 的堆与 GC 停顿及原生分配器/堆外内存，并发与过载层讲线程池与舱壁、事件循环与 GIL、锁竞争与伪共享、进程内背压与内存队列，客户端与协议层讲 HTTP/gRPC 连接池、客户端 DNS/TLS/Keepalive、序列化负载放大与正则/解析器 CPU DoS，异步与工作流层讲消息消费者重平衡、任务队列与幂等、持久化执行与 Schema/API 版本兼容，韧性与诊断层讲优雅启停与探针、运行时热重载与 SDK 膨胀、线上低开销剖析取证与服务自愈降级。",
    "book": "{n} 篇：20 篇正文 + 2 篇索引卷（运行时 Runbook 总表与公开事故案例库、运行时算术速查），另有总览（RT-00）",
    "code": None,
    "meta": [
        ("配图", "{figs} 张，从 spec 生成，SVG 提交在仓库里"),
        (
            "来源",
            "只用公开来源：语言运行时源码与官方文档、IETF RFC、开源项目 Issue/PR 和公开事故复盘",
        ),
        (
            "复算脚本",
            "<code>tools/arith.py</code> 与 <code>calc/01–20.py</code> 覆盖 GC 停顿、连接池排队、重平衡风暴与进程诊断算术，只用标准库",
        ),
    ],
    "btn3": ("Runbook 总表与案例库", f"{SITE}/sre-runtime/21-runtime-runbook-index/"),
}

PLT = {
    "repo": "sre-platform",
    "name": "SRE-Platform",
    "unit": "篇",
    "wide": True,
    "desc": "面向 SRE 的平台工程与云交付可靠性体系：贯穿状态与漂移、交付与自依赖、容量与经济性、验证与冷启动四个维度。声明式底座层讲 Terraform/OpenTofu State 切分与误删防线、基础设施漂移与导入治理、Crossplane/CRD 规模化代价与不可变镜像工厂，交付与自依赖层讲 CI/CD 自依赖破局、OCI 镜像分发与 P2P 加速、大规模 GitOps 协调与离线 Break-Glass 工程，多集群平台层讲 Cell 化舰队架构、K8s 舰队升级与 PDB 死锁、APF 多租户隔离与 IDP 黄金路径边界，容量与经济性层讲容量建模、生产压测与影子流量、云配额/限流/库存枯竭与跨 AZ/承诺折扣 FinOps，混沌与冷启动层讲混沌护栏与演练真效度、隐蔽依赖与静态稳定、云区域逃生与区域级零依赖冷启动 DAG。",
    "book": "{n} 篇：20 篇正文 + 2 篇索引卷（平台工程 Runbook 总表与公开事故案例库、可靠性算术速查），另有总览（PLT-00）",
    "code": None,
    "meta": [
        ("配图", "{figs} 张，从 spec 生成，SVG 提交在仓库里"),
        (
            "来源",
            "只用公开来源：云厂商官方事故复盘、Terraform / Kubernetes / Argo CD / Envoy / Karpenter 等开源文档与 Issue/PR 和安全公告",
        ),
        (
            "复算脚本",
            "<code>tools/arith.py</code> 与 <code>calc/01–20.py</code> 覆盖状态锁排队、爆炸半径、镜像分发、N+1/FinOps 与冷启动放大，只用标准库",
        ),
    ],
    "btn3": ("Runbook 总表与案例库", f"{SITE}/sre-platform/21-platform-runbook-index/"),
}

EDGE = {
    "repo": "sre-edge",
    "name": "SRE-Edge",
    "unit": "篇",
    "wide": True,
    "desc": "面向 SRE 的全球边缘、CDN 与端侧韧性工程体系：聚焦中心数据中心机房墙外的全部故障面，贯穿路由与收敛、命中与护源、端网与体验、经济与韧性四个维度。全球接入与路由层讲 Anycast/BGP 优雅排空、全球权威 DNS 调度、多 CDN 融合编排与边缘 TLS 1.3/QUIC/HTTP/3，缓存与源站防线层讲多级缓存与 Origin Shield、Cache Key/Vary 防毒化、请求折叠抗惊群与全球刷新，边缘计算与流量治理层讲 V8 Isolate/Wasm 边缘计算、边缘 KV 最终一致性、线速抗 DDoS/WAF 与流媒体分发，端侧与移动韧性层讲移动端弱网与连接迁移、退避抖动与重试预算、客户端分阶段放量/18 个月长尾兼容与离线优先同步，边缘可观测与经济性层讲 RUM/W3C NEL/住宅拨测四维观测、边缘日志采样降本、95 计费与回源 FinOps 以及全球边缘混沌演练与整网逃逸。",
    "book": "{n} 篇：20 篇正文 + 2 篇索引卷（边缘排障 Runbook 总表与公开事故案例库、边缘可靠性算术速查），另有总览（EDGE-00）",
    "code": None,
    "meta": [
        ("配图", "{figs} 张，从 spec 生成，SVG 提交在仓库里"),
        (
            "来源",
            "只用公开来源：IETF RFC / W3C 规范、ACM SIGCOMM / NSDI 论文、CDN 与云厂商公开事故复盘和开源源码文档",
        ),
        (
            "复算脚本",
            "<code>tools/arith.py</code> 与 <code>calc/01–20.py</code> 覆盖 DNS TTL 排空、回源倍率、重试放大、RUM 幸存者偏差、95 计费悬崖与单 POP 溢出红线，只用标准库",
        ),
    ],
    "btn3": ("Runbook 总表与案例库", f"{SITE}/sre-edge/21-edge-runbook-index/"),
}

SRE_BOOKS = [SRE, NET, SYS, DATA, SEC, OBS, CTL, FAC, AI, RT, PLT, EDGE]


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


def series_card(s):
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
    wide = " wide" if s.get("wide") else ""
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
          <a class="btn" href="{btn3_href}">{btn3_label}</a>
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
    for s in [*SERIES, *SRE_BOOKS, NGINX]:
        n = len(chapters(s))
        unit = s.get("unit", "章")
        items.append(
            f'<li><a href="{SITE}/{s["repo"]}/"><span class="name">{s["name"]}</span>'
            f'<span class="repo">{s["repo"]}</span><span class="count">{n} {unit}</span></a></li>'
        )
    return "".join(items)


def totals():
    book = sum(len(chapters(s)) for s in [*SERIES, *SRE_BOOKS, NGINX])
    nb = sum(len(list((ROOT / s["repo"] / "colab").glob("*.ipynb"))) for s in SERIES)
    return len(SERIES), book, nb


def main():
    global ROOT
    args = sys.argv[1:]
    if args == ["--repos"]:
        print(" ".join(s["repo"] for s in [*SERIES, *SRE_BOOKS, NGINX]))
        return
    check = "--check" in args
    paths = [a for a in args if a != "--check"]
    if len(paths) != 1 or paths[0].startswith("-"):
        sys.exit(__doc__)
    ROOT = Path(paths[0]).resolve()
    n, book, nb = totals()
    cards = "".join(series_card(s) for s in SERIES)
    sre_cards = "".join(series_card(s) for s in SRE_BOOKS)
    sre_total = sum(len(chapters(s)) for s in SRE_BOOKS)
    tpl = (TOOLS / "index.tpl.html").read_text(encoding="utf-8")
    html = (
        tpl.replace("{{SERIES_CARDS}}", cards)
        .replace("{{SHELF}}", shelf())
        .replace("{{SRE_CARDS}}", sre_cards)
        .replace("{{SRE_SERIES_TOTAL}}", str(len(SRE_BOOKS)))
        .replace("{{SRE_BOOK_TOTAL}}", str(sre_total))
        .replace("{{SRE_TOTAL}}", str(len(chapters(SRE))))
        .replace("{{NET_TOTAL}}", str(len(chapters(NET))))
        .replace("{{SYS_TOTAL}}", str(len(chapters(SYS))))
        .replace("{{DATA_TOTAL}}", str(len(chapters(DATA))))
        .replace("{{SEC_TOTAL}}", str(len(chapters(SEC))))
        .replace("{{OBS_TOTAL}}", str(len(chapters(OBS))))
        .replace("{{CTL_TOTAL}}", str(len(chapters(CTL))))
        .replace("{{FAC_TOTAL}}", str(len(chapters(FAC))))
        .replace("{{AI_TOTAL}}", str(len(chapters(AI))))
        .replace("{{RT_TOTAL}}", str(len(chapters(RT))))
        .replace("{{PLT_TOTAL}}", str(len(chapters(PLT))))
        .replace("{{EDGE_TOTAL}}", str(len(chapters(EDGE))))
        .replace("{{NGINX_CARD}}", series_card(NGINX))
        .replace("{{BOOK_TOTAL}}", str(book))
        .replace("{{NB_TOTAL}}", str(nb))
        .replace("{{SERIES_TOTAL}}", str(n))
        .replace("{{ATLAS_TOTAL}}", str(len(chapters(ATLAS))))
    )
    out = OUT / "index.html"
    if check:
        old = out.read_text(encoding="utf-8")
        if old != html:
            diff = difflib.unified_diff(
                old.splitlines(), html.splitlines(), "index.html", "generated", lineterm="", n=0
            )
            print("\n".join(line[:300] for line in diff))
            sys.exit("index.html is stale: run python3 tools/build.py <dir> and commit it")
        print(f"index.html is up to date: {book} chapters, {nb} notebooks")
        return
    out.write_text(html, encoding="utf-8")
    print(f"index.html written: {book} chapters, {nb} notebooks")


if __name__ == "__main__":
    main()
