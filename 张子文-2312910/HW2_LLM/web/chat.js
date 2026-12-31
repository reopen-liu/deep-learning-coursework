const $ = selector => document.querySelector(selector);
const input = $('textarea'), log = $('#log'), send = $('.primary');
const hint = $('footer').textContent;
const history = [];
$('#clear').onclick = () => location.reload();
for (const option of document.querySelectorAll('.options button')) {
  option.onclick = () => { input.value = option.textContent; input.focus(); };
}
input.onkeydown = event => {
  if (event.key === 'Enter' && !event.shiftKey && !event.isComposing) {
    event.preventDefault();
    if (!send.disabled) $('form').requestSubmit();
  }
};
function bubble(role, text) {
  const item = document.createElement('article');
  item.className = role;
  item.textContent = text;
  log.append(item);
  log.scrollTop = log.scrollHeight;
  return item;
}
$('form').onsubmit = async event => {
  event.preventDefault();
  const content = input.value.trim();
  if (!content || send.disabled) return;
  const message = {role: 'user', content};
  send.disabled = true;
  $('#intro').hidden = true;
  bubble('user', content);
  input.value = '';
  const reply = bubble('assistant', '正在思考…');
  $('footer').textContent = '本地生成中…';
  try {
    const response = await fetch('/v1/chat/completions', {
      method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({messages: history.concat(message), stream: true,
                            temperature: 0.65, max_tokens: 512})
    });
    if (!response.ok) throw Error('模型无法处理请求，请缩短消息或新建对话。');
    const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
    let pending = '', answer = '', finished = false;
    while (!finished) {
      const {done, value} = await reader.read();
      if (done) break;
      const lines = (pending + value).split('\n');
      pending = lines.pop();
      for (const line of lines) {
        if (!line.startsWith('data:')) continue;
        const data = line.slice(5).trim();
        if (data === '[DONE]') { finished = true; break; }
        const chunk = JSON.parse(data);
        if (chunk.error) throw Error(chunk.error.message);
        answer += chunk.choices[0]?.delta?.content || '';
        reply.textContent = answer;
        log.scrollTop = log.scrollHeight;
      }
    }
    if (!answer || !finished) throw Error('生成中断，请重试。');
    history.push(message, {role: 'assistant', content: answer});
    if (history.length > 6) history.splice(0, 2);
  } catch (error) {
    reply.textContent = error.message;
    if (!input.value) input.value = content;
  } finally {
    send.disabled = false;
    $('footer').textContent = hint;
    input.focus();
  }
};
