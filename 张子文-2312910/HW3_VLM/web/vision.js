const $ = selector => document.querySelector(selector);
const input = $('textarea'), file = $('input'), picture = $('#picture');
const preview = $('#preview'), result = $('article'), send = $('.primary');
const hint = $('footer').textContent;
let busy = false;
$('#reset').onclick = () => location.reload();
$('#choose').onclick = () => file.click();
for (const option of document.querySelectorAll('.options button')) {
  option.onclick = () => { input.value = option.textContent; input.focus(); };
}
function show(url, name) {
  picture.src = url;
  picture.hidden = false;
  $('#name').textContent = name;
  result.hidden = true;
  $('footer').textContent = hint;
  send.disabled = false;
}
$('#example').onclick = () => {
  const chart = document.createElement('canvas');
  chart.width = 640;
  chart.height = 360;
  const ctx = chart.getContext('2d');
  ctx.fillStyle = 'white';
  ctx.fillRect(0, 0, 640, 360);
  ctx.textAlign = 'center';
  ctx.fillStyle = '#1e302e';
  ctx.font = 'bold 28px sans-serif';
  ctx.fillText('每月借书量（本）', 320, 44);
  ctx.font = '24px sans-serif';
  [30, 50, 20, 40].forEach((n, j) => {
    const x = 110 + 140 * j;
    ctx.fillStyle = '#5343a5';
    ctx.fillRect(x - 40, 300 - n * 4, 80, n * 4);
    ctx.fillStyle = '#1e302e';
    ctx.fillText(n, x, 290 - n * 4);
    ctx.fillText((j + 1) + '月', x, 334);
  });
  show(chart.toDataURL(), '示例 · 每月借书量');
  input.value = '哪个月借书量最高？比最低的月份多多少本？';
};
async function loadImage(f) {
  if (!f || busy) return;
  busy = true;
  send.disabled = true;
  $('#example').disabled = true;
  try {
    if (!['image/png','image/jpeg','image/webp'].includes(f.type) || f.size > 10485760)
      throw Error('请选择 10 MB 以内的 JPG、PNG 或 WebP 图片。');
    const image = await createImageBitmap(f);
    const ratio = Math.min(1, 1280 / Math.max(image.width, image.height));
    const canvas = document.createElement('canvas');
    canvas.width = Math.max(1, Math.round(image.width * ratio));
    canvas.height = Math.max(1, Math.round(image.height * ratio));
    const ctx = canvas.getContext('2d');
    ctx.fillStyle = 'white';
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    ctx.drawImage(image, 0, 0, canvas.width, canvas.height);
    image.close();
    show(canvas.toDataURL('image/jpeg', 0.92), f.name);
  } catch (error) {
    $('footer').textContent = error.message;
    send.disabled = picture.hidden;
  } finally {
    busy = false;
    $('#example').disabled = false;
    file.value = '';
  }
}
file.onchange = () => loadImage(file.files[0]);
preview.ondragover = event => { event.preventDefault(); preview.classList.add('drag'); };
preview.ondragleave = () => preview.classList.remove('drag');
preview.ondrop = event => {
  event.preventDefault();
  preview.classList.remove('drag');
  loadImage(event.dataTransfer.files[0]);
};
$('form').onsubmit = async event => {
  event.preventDefault();
  const text = input.value.trim();
  if (busy || !text || picture.hidden) return;
  busy = send.disabled = $('#choose').disabled = $('#example').disabled = true;
  result.hidden = false;
  result.textContent = '正在本地分析图片…';
  result.scrollIntoView();
  try {
    const content = [{type:'image_url', image_url:{url:picture.src}}, {type:'text', text}];
    const response = await fetch('/v1/chat/completions', {
      method:'POST', headers:{'Content-Type':'application/json'},
      body:JSON.stringify({messages:[{role:'user',content}], temperature:0.1, max_tokens:512})
    });
    const data = await response.json();
    if (!response.ok) throw Error(data.error?.message || '图片处理失败，请换一张图重试。');
    result.textContent = data.choices[0].message.content || '模型未返回内容，请重试。';
  } catch (error) {
    result.textContent = error.message;
  } finally {
    busy = send.disabled = $('#choose').disabled = $('#example').disabled = false;
    result.scrollIntoView({block:'nearest'});
  }
};
