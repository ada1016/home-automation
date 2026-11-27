const $ = id => document.getElementById(id);
const inputs = [...document.querySelectorAll('.digits input')];
let token = '', reading = '';
function display(data) {
  for (const id of ['account','name','privacy','phone','address']) $(id).textContent = (data.details || {})[id] || '';
  const latest = (data.history || [])[0];
  $('latest-date').textContent = latest?.date || '—';
  $('latest-reading').textContent = latest?.reading || '—';
}
async function load() {
  $('loading').hidden = false; $('load-error').textContent = ''; $('retry').hidden = true;
  try {
    const [session, account] = await Promise.all([fetch('/api/session', {cache:'no-store'}), fetch('/api/account', {cache:'no-store'})]);
    if (!session.ok) throw Error('無法連線至伺服器。');
    const data = await account.json(); if (!account.ok) throw Error(data.error);
    token = (await session.json()).token; display(data); $('page').hidden = false;
  } catch (e) { $('load-error').textContent = e.message || '無法載入資料。'; $('retry').hidden = false; }
  finally { $('loading').hidden = true; }
}
$('retry').addEventListener('click', load);
inputs.forEach((input, i) => {
  input.addEventListener('input', () => { const digits = input.value.replace(/[^0-9]/g, ''); input.value = digits.slice(-1); if (input.value && i < 3) inputs[i+1].focus(); });
  input.addEventListener('keydown', e => { if (e.key === 'Backspace' && !input.value && i > 0) inputs[i-1].focus(); });
  input.addEventListener('paste', e => { const text = e.clipboardData.getData('text').replace(/\D/g, ''); if (text.length > 1) { e.preventDefault(); [...text.slice(0, 4-i)].forEach((v, n) => inputs[i+n].value = v); inputs[Math.min(i+text.length, 3)].focus(); } });
});
$('clear').addEventListener('click', () => { inputs.forEach(i => i.value = ''); $('error').textContent = ''; inputs[0].focus(); });
$('form').addEventListener('submit', e => { e.preventDefault(); reading = inputs.map(i => i.value).join(''); if (!/^\d{4}$/.test(reading)) { $('error').textContent = '請輸入四位數字。'; return; } $('error').textContent = ''; $('review-reading').textContent = reading; $('entry-actions').hidden = true; $('review').hidden = false; inputs.forEach(i => i.disabled = true); });
$('edit').addEventListener('click', () => { $('review').hidden = true; $('entry-actions').hidden = false; inputs.forEach(i => i.disabled = false); });
$('send').addEventListener('click', async () => {
  $('send').disabled = $('edit').disabled = true; $('send').textContent = '送出中…';
  try {
    const response = await fetch('/api/submit', {method:'POST',headers:{'Content-Type':'application/json','X-Submission-Token':token},body:JSON.stringify({reading})});
    const data = await response.json();
    if (!response.ok && !data.uncertain) { $('error').textContent = data.error || '無法送出，請稍後再試。'; return; }
    if (response.ok) display(data);
    $('message').textContent = response.ok && data.confirmation ? (data.message || `自報度數成功!您所填的度數為${reading}`) : '無法確認送出結果。請先向天然氣公司確認紀錄，再決定是否重試。';
    $('review').hidden = true; $('result-actions').hidden = false;
  } catch (_) { $('message').textContent = '連線中斷，度數可能已送出。請先向天然氣公司確認紀錄，再決定是否重試。'; $('review').hidden = true; $('result-actions').hidden = false; }
  finally { $('send').disabled = $('edit').disabled = false; $('send').textContent = '確認並送出'; }
});
$('again').addEventListener('click', () => { $('result-actions').hidden = true; $('entry-actions').hidden = false; $('message').textContent = '請由左至右，將天然氣計量表上的數字填入空格裏!!'; $('clear').click(); inputs.forEach(i => i.disabled = false); load(); });
if ('serviceWorker' in navigator) navigator.serviceWorker.register('/sw.js').catch(() => {});
load();
