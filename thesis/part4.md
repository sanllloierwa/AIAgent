# 七、进度安排

本文以开题通过为第 1 周，共 20 周，划分为需求与设计、原型开发、系统集成、实验评估、论文撰写五个阶段，并在关键节点设置评审与缓冲，如表 13 所示。

{{TCAP:表13  研究进度安排}}
{{TW:2.2,7.6,5.4}}
| 周次 | 阶段任务 | 里程碑与产出 |
|---|---|---|
| 第 1—2 周 | 文献调研、用户访谈、需求分析；细化研究问题与评价指标 | 开题报告定稿；需求清单与场景脚本 |
| 第 3—4 周 | 总体架构设计；Slide IR schema 与版式契约；界面原型 | 架构评审通过；IR v0.1 与接口文档 |
| 第 5—6 周 | 参考图解析、布局匹配、设计令牌归纳；HTML 渲染器 | 图与文到样板的可演示原型 |
| 第 7—8 周 | 页级流式管线、首屏优先调度、检查点与缓存 | 首完整页 15 秒内的生成演示 |
| 第 9—11 周 | 直接操作编辑器、自然语言指令、版本与撤销 | 三通道内测版；10 人可用性走查 |
| 第 12—13 周 | 约束校验与自动修复；PPTX 导出与一致性检查 | 功能冻结；导出报告 |
| 第 14 周 | 系统集成、性能优化、部署与文档 | 系统 v1.0；部署与使用手册 |
| 第 15 周 | 自动指标实验（30 主题、10 样板、100 指令） | 实验数据与误差分析 |
| 第 16—17 周 | 用户实验（18 人）、问卷与访谈、数据分析 | 实验报告；统计结果 |
| 第 18 周 | 论文初稿撰写 | 论文初稿（约 1.5 万字） |
| 第 19 周 | 修改、查重、预答辩、补充实验 | 送审稿；预答辩意见回复 |
| 第 20 周 | 答辩准备、代码与数据归档 | 终稿、演示视频、归档材料 |

进度安排中预留了约两周的缓冲（第 14 周与第 19 周），用于应对模型接口不稳定、用户实验招募延迟等风险。若第 12 周功能冻结时仍有模块未完成，优先保证“生成—编辑—导出”主链路，样板归纳的高级微调与原生图表导出可作为后续工作。

# 八、预期成果

本文预期形成以下成果。

- **一套可部署的 Web 系统**：支持文本与图片输入、参考图样板归纳、页级流式生成、三通道编辑、HTML/PPTX/PDF 导出与版本管理；提供源码、部署脚本与使用文档。
- **一篇毕业设计（论文）**：系统阐述 Slide IR 的表示方法、样板归纳流程、实时生成架构与三通道编辑机制，并给出完整的实验评估与讨论，篇幅不少于 1.5 万字。
- **一组可复现的实验材料**：30 个主题的生成任务集、10 套参考样板、100 条中文编辑指令及标注、用户实验问卷与匿名化数据，用于后续研究复现。
- **可选成果**：申请软件著作权 1 项；录制 5 分钟系统演示视频；整理 1 篇会议/期刊投稿论文（视实验结果与时间而定）。

在指标层面，预期达到：骨架 5 秒内可见、首完整页 15 秒内可见、12 页演示文稿 120 秒内完成；布局溢出率低于 5%；PPTX 可打开率 100%、文本可编辑页占比不低于 90%；18 名非专业用户的任务完成率不低于 90%，典型修改任务耗时较 HTML 源码编辑降低 50% 以上，SUS 不低于 75。

# 九、可行性分析

## 9.1 技术可行性

本文所依赖的技术均有成熟的开源实现或稳定的商业接口。前端可采用 Vue 3 与 TypeScript，直接操作基于 `contenteditable` 与指针事件即可实现，无需从零构建富文本引擎；后端 FastAPI 原生支持异步与 SSE，适合流式事件推送；HTML 渲染使用 Jinja2 模板与 Reveal.js，PPTX 导出使用 python-pptx，PDF/PNG 导出使用无头 Chromium；参考图解析可调用视觉语言模型接口，OCR 可使用 PaddleOCR 作为交叉校验[21]。上述技术均有充分文档与社区案例，单人在毕业设计周期内完成主链路是可行的。

## 9.2 前期工作基础

项目组已完成 MajorAgent 原型，具备直接复用的基础：其一，已实现“联网研究—大纲生成—逐节展开—合并渲染”的完整流水线，以及两阶段 RAG 摘要与梯度注入，事实性优化有前期数据支撑；其二，已实现 Reveal.js 的 HTML 输出、主题与字号偏好、自动配图与用户图片占位符替换，渲染侧无需从零开始；其三，已实现用户注册/登录、偏好持久化与 Gradio Web 界面，具备基本的交互与部署经验；其四，已生成 49 页的阶段汇报演示文稿，验证了系统在真实主题上的可用性。现有代码约 2000 行 Python，模块边界清晰，便于重构为 IR 驱动的服务。

## 9.3 条件保障

开发环境为一台具备 16GB 内存的 Windows 笔记本，安装 Python 3.11、Node.js 与 Chromium 即可完成开发与测试；模型调用使用 DeepSeek API，视觉解析可选用国内可访问的多模态接口，按 60 份生成任务、100 条编辑指令与 50 次样板归纳估算，配合缓存与限量重试，费用可控制在数百元级；用户实验可在校内招募，利用教室或实验室完成，单次实验约 90 分钟；指导教师可在研究设计、实验方案与论文写作上提供指导。时间上，20 周安排留有缓冲，关键路径（IR、编辑闭环、导出）均可在前 13 周完成。

## 9.4 风险与应对

研究过程中的主要风险及应对措施如表 14 所示。

{{TCAP:表14  主要风险与应对措施}}
{{TW:4.4,1.6,1.6,7.6}}
| 风险 | 可能性 | 影响 | 应对措施 |
|---|---|---|---|
| 视觉模型对参考图的元素识别不稳定 | 中 | 中 | 采用 VLM 与 OCR、颜色聚类交叉校验；设置置信度阈值与内置模板回退；允许人工确认关键令牌 |
| 大模型输出的 IR JSON 不合规 | 中 | 高 | JSON Schema 约束、少样本示例、失败重试与局部重生成；降级为默认版式并标记待修复 |
| 布局溢出与视觉瑕疵 | 高 | 中 | 浏览器真实测量 + 代价递增修复；设置最小字号、对比度、安全边距硬约束；人工抽检 |
| PPTX 导出保真度不足 | 中 | 中 | 文本、图片、基础形状原生映射；复杂特效降级并标注；导出后自动校验与差异报告 |
| 用户实验招募与时间冲突 | 中 | 中 | 提前两周招募并设置备选被试；提供线上实验选项；控制单次时长不超过 90 分钟 |
| 模型接口时延或费用超预期 | 中 | 中 | 首屏优先与页级并行；快慢模型分工；缓存检索、图片与样板结果；设置每日调用上限 |
| 研究范围蔓延导致延期 | 中 | 高 | 明确 MVP 与边界；第 12 周功能冻结；非核心功能（协同、原生图表）列为后续工作 |

# 十、参考文献

[1] FU T J, WANG W Y, MCDUFF D, et al. DOC2PPT: automatic presentation slides generation from scientific documents[C]//Proceedings of the AAAI Conference on Artificial Intelligence. 2022.

[2] ZHENG H, GUAN X, KONG H, et al. PPTAgent: generating and evaluating presentations beyond text-to-slides[C]//Proceedings of the 2025 Conference on Empirical Methods in Natural Language Processing. 2025: 14402-14418.

[3] GE J, WANG Z Z, ZHOU X, et al. AutoPresent: designing structured visuals from scratch[C]//Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition. 2025: 2902-2911.

[4] TANG W, XIAO J, JIANG W, et al. SlideCoder: layout-aware RAG-enhanced hierarchical slide generation from design[C]//Proceedings of the 2025 Conference on Empirical Methods in Natural Language Processing. 2025: 9015-9039.

[5] PANG W, LIN K Q, JIAN X, et al. Paper2Poster: towards multimodal poster automation from scientific papers[C]//Advances in Neural Information Processing Systems 38: Datasets and Benchmarks Track. 2025.

[6] LEWIS P, PEREZ E, PIKTUS A, et al. Retrieval-augmented generation for knowledge-intensive NLP tasks[C]//Advances in Neural Information Processing Systems 33. 2020: 9459-9474.

[7] YAO S, ZHAO J, YU D, et al. ReAct: synergizing reasoning and acting in language models[C]//Proceedings of the 11th International Conference on Learning Representations. 2023.

[8] SI C, ZHANG Y, LI R, et al. Design2Code: benchmarking multimodal code generation for automated front-end engineering[C]//Proceedings of the 2025 Conference of the Nations of the Americas Chapter of the Association for Computational Linguistics. 2025: 3956-3974.

[9] ZHANG J, GUO J, SUN S, et al. LayoutDiffusion: improving graphic layout generation by discrete diffusion probabilistic models[C]//Proceedings of the IEEE/CVF International Conference on Computer Vision. 2023: 7226-7236.

[10] SHNEIDERMAN B. Direct manipulation: a step beyond programming languages[J]. Computer, 1983, 16(8): 57-69.

[11] BROOKE J. SUS: a "quick and dirty" usability scale[M]//JORDAN P W, THOMAS B, WEERDMEESTER B A, et al. Usability Evaluation in Industry. London: Taylor & Francis, 1996: 189-194.

[12] HART S G, STAVELAND L E. Development of NASA-TLX (Task Load Index): results of empirical and theoretical research[M]//HANCOCK P A, MESHKATI N. Human Mental Workload. Amsterdam: North-Holland, 1988: 139-183.

[13] EL HATTAB H. Reveal.js: the HTML presentation framework[EB/OL]. (2024)[2026-11-19]. https://revealjs.com/.

[14] MARP TEAM. Marp: markdown presentation ecosystem[EB/OL]. [2026-11-19]. https://marp.app/.

[15] FU A. Slidev: presentation slides for developers[EB/OL]. [2026-11-19]. https://sli.dev/.

[16] BRYAN P, NOTTINGHAM M. JSON Patch: RFC 6902[S/OL]. IETF, 2013[2026-11-19]. https://www.rfc-editor.org/rfc/rfc6902.

[17] SCANNELL S. python-pptx: create, read and update PowerPoint files[EB/OL]. [2026-11-19]. https://python-pptx.readthedocs.io/.

[18] MICROSOFT. Microsoft 365 Copilot[EB/OL]. [2026-11-19]. https://www.microsoft.com/microsoft-365/copilot.

[19] GAMMA. Gamma: AI presentation maker[EB/OL]. [2026-11-19]. https://gamma.app/.

[20] 金山办公. WPS AI[EB/OL]. [2026-11-19]. https://ai.wps.cn/.

[21] PaddlePaddle. PaddleOCR: multilingual OCR toolkit[EB/OL]. [2026-11-19]. https://github.com/PaddlePaddle/PaddleOCR.

# 附录 A  Slide IR 示例

以下示例展示一页“双栏对比”页面的 IR。`blocks` 描述语义内容，`overrides` 记录用户对右侧图片的轻微右移；渲染器有覆盖时按覆盖坐标定位，无覆盖时按版式原型自动排版。完整 schema 将在论文附录与代码仓库中给出。

```json
{
  "version": "1.0",
  "meta": {
    "title": "大模型驱动的演示文稿生成",
    "lang": "zh-CN",
    "aspect": "16:9"
  },
  "theme": {
    "colors": {
      "bg": "#FFFFFF",
      "fg": "#1B2A3A",
      "primary": "#1F4E79",
      "accent": "#E67E22"
    },
    "fonts": {
      "heading": "Microsoft YaHei",
      "body": "Microsoft YaHei"
    },
    "scale": [12, 16, 20, 28, 40, 56],
    "spacing": 24,
    "radius": 10
  },
  "slides": [
    {
      "id": "s03",
      "layout": "two_col",
      "title": "传统方法与生成式方法的对比",
      "blocks": [
        {
          "id": "b1",
          "type": "text",
          "role": "left",
          "slot": "left",
          "content": [
            {"type": "bullet", "text": "依赖人工模板，版式固定"},
            {"type": "bullet", "text": "内容与样式耦合，修改成本高"},
            {"type": "bullet", "text": "难以根据参考图迁移风格"}
          ]
        },
        {
          "id": "b2",
          "type": "image",
          "role": "right",
          "slot": "right",
          "src": "asset://demo/compare.png",
          "fit": "cover",
          "alt": "两种方法的流程对比示意图"
        }
      ],
      "overrides": {
        "b2": {"box": [0.54, 0.22, 0.38, 0.58]}
      },
      "notes": "强调结构化表示对编辑能力的支撑。",
      "source_refs": ["src-02", "src-05"]
    }
  ]
}
```

# 附录 B  自然语言编辑指令示例

下表给出部分标注示例，用于编辑引擎的训练、评测与错误分析。每条指令包含用户原话、期望的语义操作与成功判据；“期望操作”不要求模型逐字输出，而要求最终 IR 变更等价。

{{TCAP:表15  自然语言编辑指令与期望操作示例}}
{{TW:1.2,5.4,5.4,3.2}}
| 编号 | 用户指令 | 期望语义操作 | 约束与判据 |
|---|---|---|---|
| E01 | 把标题改成“面向非专业用户的 PPT 编辑” | 设置标题文本 | 文本一致，不换行溢出 |
| E02 | 这页字太多了，压缩成三条 | 重写正文为三条要点 | 保留关键事实，列表不超过三条 |
| E03 | 改成左边文字、右边图片的两栏 | 切换双栏版式并分配槽位 | 两栏不重叠，图片比例协调 |
| E04 | 标题再大一号，颜色用品牌蓝 | 调整标题字号阶与主色令牌 | 不超过最大字号，对比度合规 |
| E05 | 把最后两页删掉 | 删除页面 | 页数与目录同步，可撤销 |
| E06 | 第 3 页和第 4 页换一下 | 调整页面顺序 | 顺序正确，引用不失效 |
| E07 | 这张图换成实验装置的照片 | 替换图片并保持裁切比例 | 图片存在，图注更新，无拉伸 |
| E08 | 全篇换成深色主题 | 切换主题包并重渲染 | 全部页面生效，文字对比度合规 |

{{OPINION}}
