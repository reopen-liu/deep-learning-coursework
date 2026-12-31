const $ = (selector) => document.querySelector(selector);
const create = (parent, tag, text = "", cls = "") => {
  const el = document.createElement(tag);
  if (text === "×" && tag === "button") el.append(icon("close"));
  else el.textContent = text;
  el.className = cls;
  parent.append(el);
  return el;
};
const button = (parent, text, fn) => {
  const el = create(parent, "button", text);
  el.onclick = fn;
  return el;
};
const paths = {
  plus: "M12 5v14M5 12h14",
  menu: "M3 6h18M3 12h18M3 18h18",
  upload: "M12 16V3m-5 5 5-5 5 5M4 16v3a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-3",
  send: "M12 20V4m-7 7 7-7 7 7",
  stop: "M6 6h12v12H6z",
  close: "M6 6l12 12M18 6 6 18",
  arrow: "M5 12h14m-6-6 6 6-6 6",
  file: "M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8ZM14 2v6h6M8 13h8m-8 4h6",
};
function icon(name) {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("aria-hidden", "true");
  svg.classList.add("icon");
  const path = document.createElementNS(svg.namespaceURI, "path");
  path.setAttribute("d", paths[name]);
  svg.append(path);
  return svg;
}
const pages = {
  2: [
    "LocalChat",
    "本地对话",
    "深度学习问答",
    "直接提问，或选一道示例题。",
    [
      ["概念讲解", "用一个例子解释自注意力机制。"],
      ["代码实践", "用 Python 写一个稳定的 softmax 函数。"],
      ["复习提纲", "比较 CNN 和 Transformer 的特点。"],
    ],
  ],
  3: [
    "VisionChat",
    "视觉问答",
    "读图与提取文字",
    "上传一张图片，或选择问题试读示例图。",
    [
      ["图表分析", "验证集准确率在哪一轮最高？随后发生了什么？"],
      ["文字提取", "提取图中的标题、图例和数字，整理成表格。"],
      ["图片描述", "简洁描述图片的内容和布局。"],
    ],
  ],
  4: [
    "StudyAgent",
    "文档智能体",
    "查阅学习资料",
    "上传文档，或选择任务试读两份笔记。",
    [
      ["跨文档对比", "对比自注意力和交叉注意力中 Q、K、V 的来源，注明出处。"],
      [
        "查找与计算",
        "查阅自注意力笔记，用计算器求每头的维度，只写算式和出处。",
      ],
      ["复习练习", "基于两份资料设计两道简答题，附答案和出处。"],
    ],
  ],
};
const input = $("textarea"),
  log = $("#messages"),
  scrollBox = $("#scroll"),
  picker = $("#uploader");
let hw,
  files = [],
  turns = [],
  sessions = [],
  current,
  controller,
  preview;
const notice = (msg) => ($("#notice").textContent = msg);
const bottom = () => (scrollBox.scrollTop = scrollBox.scrollHeight);

async function status() {
  const info = await (await fetch("/info")).json();
  hw = info.number;
  $("#status").textContent =
    info.model + " · " + (info.ready ? "本地就绪" : "未连接");
  $("#status").className = info.ready ? "ok" : "";
  notice(
    info.ready ? "" : "请启动 Ollama 并下载 qwen3.5:4b，再点击右上角检测。",
  );
}
function historyList() {
  $("#history").replaceChildren();
  for (const session of sessions) {
    const row = create(
      $("#history"),
      "div",
      "",
      "row" + (session.id === current ? " active" : ""),
    );
    button(row, session.turns[0].content, () => {
      if (controller) return;
      reset();
      current = session.id;
      turns = session.turns.slice();
      for (const t of turns) {
        const bubble = create(log, "article", t.content, t.role);
        if (t.role === "assistant") finish(bubble, t.content, t);
      }
      $("#welcome").hidden = true;
      historyList();
      bottom();
    });
    button(row, "×", () => {
      if (controller) return;
      sessions = sessions.filter((x) => x.id !== session.id);
      if (session.id === current) reset();
      save();
    }).ariaLabel = "删除会话";
  }
}
function save() {
  try {
    localStorage.setItem("chat-v1", JSON.stringify(sessions));
  } catch {
    notice("浏览器存储空间不足，本次会话未保存。");
  }
  historyList();
}
function reset() {
  if (controller) return;
  document.body.classList.remove("open");
  log.replaceChildren();
  $("#welcome").hidden = false;
  $("#steps").replaceChildren();
  $("#trace").hidden = true;
  notice("");
  input.value = "";
  turns = [];
  current = crypto.randomUUID();
  if (hw === 2) historyList();
}

function loadFiles(list) {
  if (controller) return;
  const next = hw === 3 ? list : [...files, ...list];
  if (
    next.length > (hw === 3 ? 1 : 6) ||
    next.reduce((s, f) => s + f.size, 0) > 25 * 1024 ** 2
  )
    return notice("超出文件数量或 25 MB 大小限制");
  if (
    next.some(
      (f) =>
        !picker.accept
          .split(",")
          .some((ext) => f.name.toLowerCase().endsWith(ext)),
    )
  )
    return notice("请选择支持的文件格式");
  const draft = input.value;
  reset();
  input.value = draft;
  files = next;
  $("#sample").hidden = Boolean(files.length);
  $("#files").replaceChildren();
  if (preview) URL.revokeObjectURL(preview);
  if (hw === 3 && files.length) {
    preview = URL.createObjectURL(files[0]);
    const pic = create($("#files"), "img");
    pic.src = preview;
    pic.alt = "图片预览";
    pic.tabIndex = 0;
    pic.setAttribute("role", "button");
    pic.setAttribute("aria-label", "放大或收起预览");
    pic.onclick = () => pic.classList.toggle("large");
    pic.onkeydown = (e) => {
      if (["Enter", " "].includes(e.key)) {
        e.preventDefault();
        pic.click();
      }
    };
  }
  files.forEach((f, i) => {
    const row = create($("#files"), "div", "", "row");
    row.append(icon("file"));
    create(row, "span", f.name).title = f.name;
    button(row, "×", () => {
      if (controller) return;
      files.splice(i, 1);
      loadFiles([]);
    }).ariaLabel = "移除文件";
  });
  $("#context").textContent = files.length
    ? hw === 3
      ? "已选 1 张图片"
      : "已选 " + files.length + " 份材料"
    : "";
  if (hw === 3 && files.length)
    $("#desc").textContent = "图片已就绪，选择任务或输入你的问题。";
  else if (hw === 4 && files.length)
    $("#desc").textContent = "资料已就绪，选择任务或输入你的问题。";
  else $("#desc").textContent = pages[hw][3];
}
async function example() {
  const names = hw === 3 ? ["accuracy.png"] : ["attention.md", "decoder.md"];
  const examples = await Promise.all(
    names.map(async (name) => {
      const resp = await fetch("/examples/" + name);
      if (!resp.ok) throw Error("无法加载示例");
      return new File([await resp.blob()], name);
    }),
  );
  if (!controller) {
    files = [];
    loadFiles(examples);
  }
}

async function download(answer) {
  const data = new FormData();
  data.append("answer", answer);
  const res = await fetch("/export", { method: "POST", body: data });
  if (!res.ok) return notice("导出失败");
  const a = document.createElement("a");
  a.href = URL.createObjectURL(await res.blob());
  a.download = "学习报告.docx";
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}
function finish(bubble, text, meta, sources = []) {
  bubble.replaceChildren();
  create(bubble, "div", pages[hw][0], "name");
  const body = create(bubble, "div", "", "answer");
  // 只使用后端禁用 HTML 和远程图片后渲染的 Markdown。
  if (meta.html) body.innerHTML = meta.html;
  else body.textContent = text;
  if (sources.length) {
    const details = create(bubble, "details");
    create(details, "summary", "查看原文 · " + sources.length + " 段");
    for (const src of sources) {
      const [name, ...lines] = src.split("\n");
      const section = create(details, "div", "", "source");
      create(section, "b", name);
      create(section, "p", lines.join("\n").replace(/^#+ /gm, "").trim());
    }
  }
  const tools = create(bubble, "div", "", "meta");
  create(
    tools,
    "span",
    meta.elapsed +
      " 秒" +
      (meta.speed ? "  ·  " + meta.speed + " tokens/s" : ""),
  );
  const copy = button(tools, "复制", async () => {
    await navigator.clipboard.writeText(text);
    copy.textContent = "已复制";
    setTimeout(() => (copy.textContent = "复制"), 1500);
  });
  if (hw === 4) button(tools, "导出 Word", () => download(text));
}

async function submit() {
  if (controller) {
    controller.abort();
    return;
  }
  const question = input.value.trim();
  if (!question) return;
  if (hw !== 2 && !files.length) {
    if (matchMedia("(max-width:800px)").matches)
      document.body.classList.add("open");
    return notice("请先选择文件或载入示例");
  }
  const data = new FormData();
  data.append("question", question);
  data.append("temperature", $("#temp input").value);
  data.append(
    "history",
    JSON.stringify(
      hw === 4
        ? []
        : turns.slice(-6).map(({ role, content }) => ({ role, content })),
    ),
  );
  files.forEach((file) => data.append("files", file));
  controller = new AbortController();
  $("#send").replaceChildren(icon("stop"));
  $("#send").title = $("#send").ariaLabel = "停止生成";
  $("#welcome").hidden = true;
  $("#steps").replaceChildren();
  $("#trace").hidden = hw !== 4;
  $("#reset").disabled = true;
  input.value = "";
  notice("");
  create(log, "article", question, "user");
  const bubble = create(log, "article");
  create(bubble, "div", pages[hw][0], "name");
  const reply = create(bubble, "div", "", "pending");
  bottom();
  let answer = "",
    meta,
    truncated = false;
  const sources = new Set();
  try {
    const res = await fetch("/ask", {
      method: "POST",
      body: data,
      signal: controller.signal,
      headers: { "X-Local": "1" },
    });
    if (!res.ok) throw Error((await res.json()).detail || "请求失败");
    const reader = res.body.pipeThrough(new TextDecoderStream()).getReader();
    let buffer = "";
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      const lines = (buffer + value).split("\n");
      buffer = lines.pop();
      for (const line of lines) {
        const e = JSON.parse(line);
        if (e.error) throw Error(e.error);
        if (e.step) {
          const item = create($("#steps"), "li");
          const step =
            {
              search_notes: "检索笔记",
              read_passage: "阅读段落",
              calculate: "计算",
            }[e.step] || e.step;
          item.title = e.step + " · " + e.detail;
          create(item, "b", step);
          create(
            item,
            "div",
            e.detail.replace(
              /^\{'(?:query|number|expression)': '?(.+?)'?\} → /,
              "$1 → ",
            ),
          );
          for (const src of e.sources || []) sources.add(src);
          reply.textContent = step + "…";
        }
        if (e.text) {
          answer += e.text;
          reply.textContent = answer;
        }
        if (e.html) meta = e;
        if (e.truncated) truncated = true;
      }
      bottom();
    }
    if (!meta) throw Error("响应中断，请重试");
    finish(bubble, answer, meta, [...sources]);
    if (truncated) notice("达到长度限制，请缩小问题范围。");
    if (hw !== 4)
      turns.push(
        { role: "user", content: question },
        { role: "assistant", content: answer, ...meta },
      );
    if (hw === 2) {
      sessions = [
        { id: current, turns },
        ...sessions.filter((x) => x.id !== current),
      ].slice(0, 25);
      save();
    }
  } catch (err) {
    if (!input.value) input.value = question;
    reply.textContent =
      answer + (err.name === "AbortError" ? "（已停止）" : "（请求失败）");
    if (err.name !== "AbortError") notice(err.message);
  } finally {
    controller = null;
    $("#reset").disabled = false;
    $("#send").replaceChildren(icon("send"));
    $("#send").title = $("#send").ariaLabel = "发送";
    bottom();
  }
}
async function init() {
  await status();
  const [title, label, heading, desc, ideas] = pages[hw];
  document.title = $("#title").textContent = title;
  $("#hw").textContent = "HW " + hw;
  $("#label").textContent = label;
  $("h1").textContent = heading;
  $("#desc").textContent = desc;
  document.body.className = ["", "", "chat", "vision", "study"][hw];
  for (const [id, name] of Object.entries({
    reset: "plus",
    menu: "menu",
    send: "send",
    attach: "upload",
    drop: "upload",
  })) {
    $("#" + id).prepend(icon(name));
  }
  if (hw !== 2) {
    $("#attach").hidden = false;
    $("#attach").onclick = () => picker.click();
    const sample = $("#sample");
    sample.hidden = false;
    sample.onclick = () => example().catch((e) => notice(e.message));
    if (hw === 3) {
      const pic = create(sample, "img");
      pic.src = "/examples/accuracy.png";
      pic.alt = "训练与验证准确率折线图";
    } else {
      for (const name of ["attention.md", "decoder.md"]) {
        const note = create(sample, "div", "", "note");
        const title = create(note, "b", name);
        title.prepend(icon("file"));
        fetch("/examples/" + name)
          .then((r) => r.text())
          .then((text) => {
            const [heading, body] = text.split("\n\n");
            create(note, "strong", heading.replace(/^# /, ""));
            create(note, "span", body);
          })
          .catch(() => notice("无法预览笔记"));
      }
    }
    const caption = create(
      sample,
      "span",
      hw === 3 ? "载入示例图" : "载入两份笔记",
      "caption",
    );
    caption.append(icon("arrow"));
  }
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      const preview = $("#files img.large");
      if (preview) preview.classList.remove("large");
      else document.body.classList.remove("open");
    }
  });
  for (const [title, q] of ideas) {
    const el = button($("#ideas"), "", async () => {
      if (hw !== 2 && !files.length) await example();
      input.value = q;
      input.focus();
    });
    create(el, "b", title);
    create(el, "span", q);
    el.append(icon("arrow"));
  }
  $("#status").onclick = status;
  $("#menu").onclick = () => document.body.classList.toggle("open");
  $("main").addEventListener(
    "click",
    (e) => {
      if (!$("#menu").contains(e.target))
        document.body.classList.remove("open");
    },
    true,
  );
  $("#temp input").oninput = (e) => ($("output").textContent = e.target.value);
  $("#reset").onclick = reset;
  $("#library").hidden = hw === 2;
  $("#recent").hidden = hw !== 2;
  $("#temp").hidden = hw === 4;
  if (hw === 2) sessions = JSON.parse(localStorage.getItem("chat-v1") || "[]");
  else {
    picker.multiple = hw === 4;
    picker.accept =
      ".jpg,.jpeg,.webp,.png" + (hw === 4 ? ",.txt,.md,.docx,.pptx,.pdf" : "");
    $("#formats").textContent =
      hw === 3
        ? "PNG、JPEG、WebP · ≤ 25 MB"
        : "PDF / DOCX / PPTX / TXT / MD / 图片 · 最多 6 份，共 25 MB";
    $("#materials").textContent = hw === 3 ? "图片预览" : "学习资料";
    $("#drop").onclick = () => picker.click();
    picker.onchange = () => {
      loadFiles([...picker.files]);
      picker.value = "";
    };
    document.ondragover = (e) => e.preventDefault();
    document.ondrop = (e) => {
      e.preventDefault();
      loadFiles([...e.dataTransfer.files]);
    };
    $("#example").onclick = () => example().catch((e) => notice(e.message));
    input.placeholder = hw === 3 ? "输入关于图片的问题" : "输入本次文档任务";
  }
  reset();
  if (!$("#status").classList.contains("ok"))
    notice("请启动 Ollama 并加载 qwen3.5:4b，点击右上角检测。");
  $("form").onsubmit = (e) => {
    e.preventDefault();
    submit();
  };
  input.onkeydown = (e) => {
    if (e.key === "Enter" && !e.shiftKey && !e.isComposing) {
      e.preventDefault();
      if (!controller) submit();
    }
  };
}
init().catch((e) => notice(e.message));
