// Janela (dialog) genérica usada para criar/editar itens, telas e dados do casal.
const dlg = document.getElementById("dlg");
const form = document.getElementById("dlg-form");
const delBtn = document.getElementById("dlg-del");
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));

function openDlg(title, action, fields, v = {}, delAction = null) {
  form.action = action;
  document.getElementById("dlg-title").textContent = title;
  document.getElementById("dlg-fields").innerHTML = fields.map(([k, l, t, op]) => {
    let x = v[k]; if (x == null || x === 0) x = "";
    if (t === "area") return `<label>${l}<textarea name="${k}" rows="3">${esc(x)}</textarea></label>`;
    if (t === "sel") return `<label>${l}<select name="${k}">${op.map(o => { o = Array.isArray(o) ? o : [o, o];
      return `<option value="${esc(o[0])}" ${String(x) === o[0] ? "selected" : ""}>${esc(o[1])}</option>`; }).join("")}</select></label>`;
    return `<label>${l}<input name="${k}" type="${t}" ${t === "number" ? 'step="any" min="0" inputmode="decimal"' : ""} value="${esc(x)}"></label>`;
  }).join("");
  delBtn.hidden = !delAction;
  if (delAction) delBtn.formAction = delAction;
  dlg.showModal();
  const first = dlg.querySelector("input,textarea"); if (first) first.focus();
}

delBtn.addEventListener("click", e => { if (!confirm("Excluir? Não dá para desfazer.")) e.preventDefault(); });
dlg.addEventListener("click", e => { if (e.target === dlg) dlg.close(); });

const DEFAULTS = {gifts: {qty: 1, status: "Quero"}, guests: {status: "Pendente"}};

document.addEventListener("click", e => {
  const b = e.target.closest("[data-act]"); if (!b) return;
  const d = b.dataset;
  if (d.act === "cancel") dlg.close();
  else if (d.act === "new") openDlg("Novo item", `/tela/${d.screen}/item`, TYPES[d.type].fields, DEFAULTS[d.type] || {});
  else if (d.act === "item") {
    const it = JSON.parse(d.item);
    openDlg("Editar", `/item/${it.id}/editar`, TYPES[d.type].fields, it, `/item/${it.id}/excluir`);
  }
  else if (d.act === "newscreen") openDlg("Nova tela", "/tela/nova", [
    ["name", "Nome da tela", "text"], ["icon", "Emoji (opcional)", "text"],
    ["type", "Tipo", "sel", Object.entries(TYPES).map(([k, t]) => [k, t.ico + " " + t.label])]], {type: "tasks"});
  else if (d.act === "screen") {
    const s = JSON.parse(d.screen);
    openDlg("Editar tela", `/tela/${s.id}/editar`, [["name", "Nome", "text"], ["icon", "Emoji", "text"]], s, `/tela/${s.id}/excluir`);
  }
  else if (d.act === "couple") openDlg("Dados do casamento", "/casal", [
    ["a", "Seu nome", "text"], ["b", "Nome do(a) noivo(a)", "text"], ["date", "Data do casamento", "date"],
    ["place", "Cidade / local", "text"], ["note", "Frase ou lembrete", "text"]], JSON.parse(d.cfg));
  else if (d.act === "copy") {
    navigator.clipboard.writeText(d.text).then(() => {
      const t = document.createElement("div"); t.className = "toast"; t.textContent = "Lista copiada!";
      document.body.appendChild(t); setTimeout(() => t.remove(), 2000);
    });
  }
});
