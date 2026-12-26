const $ = (s) => document.querySelector(s);

async function api(url, corpo) {
  const r = await fetch(url, corpo && {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(corpo)
  });
  const dados = await r.json();
  if (!r.ok) throw new Error(dados.erro);
  return dados;
}

function criar(tag, texto) {
  const el = document.createElement(tag);
  el.textContent = texto;
  return el;
}

async function carregar() {
  const d = await api("/api/dados");
  $("#login").hidden = true;
  $("#painel").hidden = false;
  $("#ferramentas").replaceChildren(...d.ferramentas.map(f => criar("li", f.nome)));
  $("#usuarios").replaceChildren(...d.usuarios.map(u => criar("li", `${u.nome} (${u.email})`)));
  $("#licencas").replaceChildren(...d.licencas.map(l => {
    const li = criar("li", `${l.usuario} · ${l.ferramenta} · ${l.chave} · ${l.ativa ? "ativa" : "revogada"} `);
    const b = criar("button", l.ativa ? "Revogar" : "Reativar");
    b.onclick = () => enviar(`/api/licencas/${l.id}/alternar`, {});
    li.append(b);
    return li;
  }));
  for (const [campo, lista] of [["usuario_id", d.usuarios], ["ferramenta_id", d.ferramentas]]) {
    $(`[name=${campo}]`).replaceChildren(...lista.map(i => new Option(i.nome, i.id)));
  }
}

async function enviar(url, corpo, form) {
  try {
    await api(url, corpo);
    $("#aviso").textContent = "";
    form?.reset();
    await carregar();
  } catch (e) {
    $("#aviso").textContent = e.message;
  }
}

document.querySelectorAll("form").forEach(form => form.onsubmit = (e) => {
  e.preventDefault();
  const url = form.id === "login" ? "/api/login" : `/api/${form.dataset.tabela}`;
  enviar(url, Object.fromEntries(new FormData(form)), form);
});

carregar().catch(() => {});
