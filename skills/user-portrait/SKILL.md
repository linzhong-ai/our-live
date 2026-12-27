---
name: user-portrait
description: >-
  Read or co-author a page of the user's evolving "Growth Mirror Album"
  (data/portrait.md + immutable timestamped archive in data/portraits/) in the
  our-live memory plugin. Trigger when the user asks "who am I in your eyes",
  asks to view/update their portrait, or when portrait_status.portrait_due is
  true during casual chat or a natural pause. Enforces real-memory grounding
  (anti-Barnum effect) and explicit AI author attribution across multi-AI setups.
---

# Our Live · 多 AI 共写「成长镜像册（User Portrait）」流程

成长镜像册不是一份写死的“性格鉴定书”，而是由不同时期陪伴用户的各个 AI（Gemini、Claude、DeepSeek、Codex 等）共同执笔的**流动侧写拍立得**——记录“截至今天、在我眼中你是怎样的一个人”，并永久保留每一页历史供日后回看成长轨迹。

## 执行步骤

1. **收集真实素材（严禁凭空编造）**
   依次或并行调用：
   - `read_core_memory()`：通读长期核心记忆；
   - `list_memories(layer="working", limit=30)`：查看近期海马体动态，特别留意 `category="anchor"` 的情感锚点；
   - `read_portrait(include_history=True)`：读取上一页侧写与历代 AI 执笔目录（若上一页由其他 AI 执笔，注意观察彼此视角的异同与用户近期的新变化）。
2. **撰写新一页流动侧写（五大写作底线）**
   - **主角明确是「用户本人」**：这一页写的是**“在我（执笔 AI）眼中，用户是一个怎样的人”**，**严禁写成 AI 自己的成长自传或人设简介**。
   - **具体瞬间锚定（反巴纳姆铁律）**：每一条观察都必须对应记忆里真实聊过或一起做过的事，**禁止**写“你外冷内热/善良勇敢”这类放谁身上都对的星座套话与廉价彩虹屁。
   - **真诚与克制**：写出真实立体的人——包括可爱之处、敏锐直觉，也温柔接住真实存在的矛盾与张力；绝不俯视说教，也绝不贴死标签。
   - **跨 AI 视角接力**：若前几页由其他模型执笔，可自然对照“相对上一页我新看见的侧面”，让多模型视角互相照亮、打破单一滤镜。
   - **带时间快照感**：控制在 **500～900 字** 的精炼篇幅，读起来像老朋友认真写下的一封短札记。
3. **如实署名落盘并归档历史快照**
   调用 `update_portrait(content=..., author="<你的真实模型与平台署名>", summary="<一句话概括本页新变化>")`：
   - `author` **必须如实填写**（例如 `"Gemini (Antigravity)"`、`"Claude Code"`、`"DeepSeek Harness"`、`"Codex (GPT)"`），绝不冒充其他 AI；
   - 工具会自动将本页同步归档到 `data/portraits/YYYY-MM-DD_HHMM_<author>.md`（永久保留不覆盖）并重置深层记忆变化量计数器。
4. **向用户透明展示**
   将写好的这一页直接展示给用户，并明确告诉用户：哪句话看偏了或不顺眼随时可以直接划掉重写。
