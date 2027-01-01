const $ = (id) => document.getElementById(id);
let currentNames = [];

function escapeHTML(value) {
  return value.replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
}
function card(name, favorite=false) {
  const safe = escapeHTML(name);
  return `<article class="name-card" data-name="${safe}">
    <a class="username" href="https://www.tiktok.com/@${safe}" target="_blank" rel="noopener">@${safe}</a>
    <div class="card-actions">
      <button class="tiny copy-one" data-name="${safe}">نسخ</button>
      ${favorite ? `<button class="tiny remove" data-name="${safe}">حذف</button>` : `<button class="tiny save" data-name="${safe}">★ حفظ</button>`}
    </div></article>`;
}
function bindActions(root=document) {
  root.querySelectorAll(".copy-one").forEach(btn => btn.onclick = async () => {
    await navigator.clipboard.writeText(btn.dataset.name);
    btn.textContent = "تم النسخ";
    setTimeout(() => btn.textContent = "نسخ", 1200);
  });
  root.querySelectorAll(".save").forEach(btn => btn.onclick = async () => {
    const response = await fetch("/api/favorites", {
      method:"POST", headers:{"Content-Type":"application/json"},
      body:JSON.stringify({username:btn.dataset.name})
    });
    const data = await response.json();
    if (!response.ok) { $("message").textContent = data.error || "تعذر الحفظ"; return; }
    await refreshFavorites();
    btn.textContent = "تم الحفظ";
    btn.disabled = true;
  });
  root.querySelectorAll(".remove").forEach(btn => btn.onclick = async () => {
    await fetch("/api/favorites/" + encodeURIComponent(btn.dataset.name), {method:"DELETE"});
    await refreshFavorites();
  });
}
async function refreshFavorites() {
  const response = await fetch("/api/favorites");
  const data = await response.json();
  $("favorite-count").textContent = data.favorites.length;
  $("favorites").innerHTML = data.favorites.length
    ? data.favorites.map(n => card(n,true)).join("")
    : '<div class="empty">لم تحفظ أسماء بعد.</div>';
  bindActions($("favorites"));
}
$("generate").addEventListener("click", async () => {
  const button = $("generate");
  button.disabled = true; button.textContent = "جارٍ التوليد…";
  $("message").textContent = "";
  try {
    const response = await fetch("/api/generate", {
      method:"POST", headers:{"Content-Type":"application/json"},
      body:JSON.stringify({count:$("count").value, characters:$("characters").value})
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "حدث خطأ");
    currentNames = data.names;
    $("result-count").textContent = data.generated;
    $("results").innerHTML = currentNames.length
      ? currentNames.map(n => card(n,false)).join("")
      : '<div class="empty">لم يتم إنشاء نتائج بهذه الإعدادات.</div>';
    $("message").textContent = data.note;
    bindActions($("results"));
  } catch (error) { $("message").textContent = error.message; }
  finally { button.disabled = false; button.textContent = "✦ توليد أسماء"; }
});
$("copy-all").addEventListener("click", async () => {
  if (!currentNames.length) { $("message").textContent = "ولّد أسماء أولاً."; return; }
  await navigator.clipboard.writeText(currentNames.map(n => "@"+n).join("\n"));
  $("message").textContent = "تم نسخ جميع أسماء الدفعة.";
});
bindActions();
