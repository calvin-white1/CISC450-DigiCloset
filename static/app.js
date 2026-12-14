"use strict";

/* Digi Closet frontend: a small single-page app that talks to the Flask API.
   Sessions are cookie-based, so every fetch uses credentials: "same-origin". */

// ---------- API helper ----------

async function api(path, { method = "GET", json, form } = {}) {
  const opts = { method, credentials: "same-origin", headers: {} };
  if (json !== undefined) {
    opts.headers["Content-Type"] = "application/json";
    opts.body = JSON.stringify(json);
  } else if (form !== undefined) {
    opts.body = form; // FormData: browser sets the multipart header
  }
  const res = await fetch("/api/" + path, opts);
  let data = {};
  try { data = await res.json(); } catch (_) { /* no body */ }
  if (!res.ok) {
    const err = new Error(data.error || `Request failed (${res.status})`);
    err.status = res.status;
    throw err;
  }
  return data;
}

// ---------- DOM helpers ----------

const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => Array.from(document.querySelectorAll(sel));

function el(tag, attrs = {}, children = []) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k === "class") node.className = v;
    else if (k === "text") node.textContent = v;
    else if (k.startsWith("on") && typeof v === "function") node.addEventListener(k.slice(2), v);
    else if (v !== null && v !== undefined) node.setAttribute(k, v);
  }
  for (const c of [].concat(children)) {
    if (c == null) continue;
    node.appendChild(typeof c === "string" ? document.createTextNode(c) : c);
  }
  return node;
}

let toastTimer;
function toast(message, kind = "ok") {
  const t = $("#toast");
  t.textContent = message;
  t.className = kind;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => t.classList.add("hidden"), 3500);
}

// Run an async action, showing any backend error as a toast.
async function guard(action) {
  try { await action(); }
  catch (e) {
    if (e.status === 401) { showAuth(); toast("Please log in.", "err"); }
    else toast(e.message, "err");
  }
}

// ---------- Modal ----------

function openModal(title, bodyNodes, { onConfirm, confirmText = "Save", confirmClass = "" } = {}) {
  $("#modal-title").textContent = title;
  const body = $("#modal-body");
  body.innerHTML = "";
  [].concat(bodyNodes).forEach((n) => body.appendChild(n));

  const actions = el("div", { class: "modal-actions" }, [
    el("button", { class: "secondary", type: "button", text: "Cancel", onclick: closeModal }),
  ]);
  if (onConfirm) {
    actions.appendChild(el("button", {
      class: confirmClass, type: "button", text: confirmText,
      onclick: () => guard(async () => { if ((await onConfirm()) !== false) closeModal(); }),
    }));
  }
  body.appendChild(actions);
  $("#modal-overlay").classList.remove("hidden");
}
function closeModal() { $("#modal-overlay").classList.add("hidden"); }
$("#modal-overlay").addEventListener("click", (e) => { if (e.target.id === "modal-overlay") closeModal(); });

function field(label, name, type = "text", value = "") {
  const input = el("input", { name, type, value });
  const wrap = el("label", { text: label });
  wrap.appendChild(input);
  return { wrap, input };
}

// ---------- App state ----------

let state = { user: null, closets: [], defaultClosetId: null };

// ---------- View routing ----------

// Top-level views reachable from the nav, plus "closet-detail" which is opened by
// clicking a closet (it has no nav button of its own).
const VIEWS = ["closets", "closet-detail", "outfits", "account"];
const NAV_VIEWS = ["closets", "outfits", "account"];

// The closet whose clothing is currently open in the detail view.
let currentCloset = null;

function showView(name) {
  VIEWS.forEach((v) => $(`#${v}-view`).classList.toggle("hidden", v !== name));
  $("#auth-view").classList.add("hidden");
  // "closet-detail" lights up the Closets nav button, since it lives under Closets.
  const navActive = name === "closet-detail" ? "closets" : name;
  $$("#nav button").forEach((b) => b.classList.toggle("active", b.dataset.view === navActive));
  if (name === "closets") loadClosets();
  if (name === "outfits") loadOutfits();
  if (name === "account") loadAccount();
}

function showAuth() {
  state.user = null;
  $("#topbar").classList.add("hidden");
  VIEWS.forEach((v) => $(`#${v}-view`).classList.add("hidden"));
  $("#auth-view").classList.remove("hidden");
}

function enterApp(user) {
  state.user = user;
  $("#topbar").classList.remove("hidden");
  $("#whoami").textContent = user.username;
  showView("closets");
}

$$("#nav button").forEach((b) => b.addEventListener("click", () => showView(b.dataset.view)));

// ---------- Auth UI ----------

$("#tab-login").addEventListener("click", () => switchAuthTab("login"));
$("#tab-signup").addEventListener("click", () => switchAuthTab("signup"));

function switchAuthTab(which) {
  $("#tab-login").classList.toggle("active", which === "login");
  $("#tab-signup").classList.toggle("active", which === "signup");
  $("#login-form").classList.toggle("hidden", which !== "login");
  $("#signup-form").classList.toggle("hidden", which !== "signup");
}

$("#login-form").addEventListener("submit", (e) => {
  e.preventDefault();
  const f = e.target;
  guard(async () => {
    const user = await api("login", { method: "POST", json: {
      username: f.username.value, password: f.password.value } });
    f.reset();
    enterApp(user);
  });
});

$("#signup-form").addEventListener("submit", (e) => {
  e.preventDefault();
  const f = e.target;
  guard(async () => {
    const user = await api("signup", { method: "POST", json: {
      username: f.username.value, email: f.email.value, password: f.password.value } });
    f.reset();
    toast("Account created. Welcome!");
    enterApp(user);
  });
});

$("#logout-btn").addEventListener("click", () => guard(async () => {
  await api("logout", { method: "POST" });
  showAuth();
}));

// ---------- Closets ----------

async function loadClosets() {
  const { closets } = await api("closets");
  state.closets = closets;
  const def = closets.find((c) => c.is_default);
  state.defaultClosetId = def ? def.closet_id : null;

  const list = $("#closet-list");
  list.innerHTML = "";
  if (!closets.length) { list.appendChild(el("li", { class: "empty", text: "No closets yet." })); return; }

  for (const c of closets) {
    // Rename/Delete sit on the right; clicking anywhere else on the card opens it.
    const actions = el("div", { class: "row-actions" });
    if (!c.is_default) {
      actions.appendChild(el("button", { class: "link", text: "Rename",
        onclick: (e) => { e.stopPropagation(); renameCloset(c); } }));
      actions.appendChild(el("button", { class: "link", text: "Delete",
        onclick: (e) => { e.stopPropagation(); deleteCloset(c); } }));
    }
    const title = el("span", { class: "title", text: closetName(c) });
    const head = el("div", {}, [title]);
    if (c.is_default) head.appendChild(el("span", { class: "badge default", text: "every item" }));

    const card = el("li", { class: "card row clickable", onclick: () => openCloset(c) }, [head, actions]);
    list.appendChild(card);
  }
}

// Open one closet's clothing in the full detail view.
function openCloset(c) {
  currentCloset = c;
  $("#closet-detail-name").textContent = closetName(c);
  $("#closet-detail-hint").textContent = c.is_default
    ? "Every item you own. Removing an item here deletes it everywhere."
    : `Clothing in ${closetName(c)}. "Add clothing" puts a new item in this closet (and in All my clothing).`;
  showView("closet-detail");
  loadClothing();
}

function addCloset() {
  const { wrap, input } = field("Closet name", "name");
  openModal("New closet", [wrap, el("p", { class: "hint", text: "5-20 letters/numbers, no spaces." })], {
    confirmText: "Create",
    onConfirm: async () => {
      await api("closets", { method: "POST", json: { name: input.value } });
      toast("Closet created.");
      loadClosets();
    },
  });
  setTimeout(() => input.focus(), 0);
}
$("#add-closet-btn").addEventListener("click", addCloset);
$("#closet-back-btn").addEventListener("click", () => showView("closets"));

function renameCloset(c) {
  const { wrap, input } = field("New name", "name", "text", c.name);
  openModal(`Rename "${c.name}"`, [wrap], {
    onConfirm: async () => {
      const r = await api(`closets/${c.closet_id}`, { method: "PUT", json: { name: input.value } });
      toast(r.message || "Renamed.");
      loadClosets();
    },
  });
}

function deleteCloset(c) {
  openModal(`Delete "${c.name}"?`, [
    el("p", { class: "hint", text: "Its clothing stays in All my clothing. Its outfits and their wear history are deleted." }),
  ], {
    confirmText: "Delete", confirmClass: "danger-btn",
    onConfirm: async () => {
      const r = await api(`closets/${c.closet_id}`, { method: "DELETE" });
      toast(r.message || "Deleted.");
      loadClosets();
    },
  });
}

// ---------- Clothing (shown inside a closet's detail view) ----------

function clothingLabel(it) {
  return `${it.color} ${it.type} (${it.material})`;
}

// The default closet is shown to the user as "All my clothing" everywhere,
// since it holds every item.
function closetName(c) {
  return c.is_default ? "All my clothing" : c.name;
}
function closetNameById(id) {
  const c = state.closets.find((x) => x.closet_id === id);
  return c ? closetName(c) : "a closet";
}

// Load the clothing for the closet currently open in the detail view.
async function loadClothing() {
  if (!currentCloset) return;
  const list = $("#clothing-list");
  list.innerHTML = "";
  const items = (await api(`closets/${currentCloset.closet_id}/clothing`)).clothing;
  if (!items.length) {
    list.appendChild(el("li", { class: "empty", text: "No clothing in this closet yet." }));
    return;
  }
  for (const it of items) {
    const card = el("li", { class: "card" });
    if (it.has_image) {
      card.appendChild(el("img", { class: "thumb", src: `/api/clothing/${it.clothing_id}/image`, alt: clothingLabel(it) }));
    } else {
      card.appendChild(el("div", { class: "thumb placeholder", text: "No picture" }));
    }
    card.appendChild(el("div", { class: "title", text: clothingLabel(it) }));
    card.appendChild(el("div", { class: "row-actions" }, [
      el("button", { class: "link", text: "Edit", onclick: () => editClothing(it) }),
      el("button", { class: "link", text: "Picture", onclick: () => pictureModal(it) }),
      el("button", { class: "link", text: "Closets", onclick: () => clothingClosets(it) }),
    ]));
    list.appendChild(card);
  }
}

// Add a clothing item to the closet currently open. New items always go to the
// open closet (and the backend also puts them in All my clothing).
function addClothing() {
  if (!currentCloset) { toast("Open a closet first.", "err"); return; }
  const type = field("Type (shirt, pants...)", "type");
  const color = field("Color", "color");
  const material = field("Material", "material");
  const where = currentCloset.is_default
    ? "It goes into All my clothing."
    : `It goes into ${closetName(currentCloset)} and All my clothing.`;

  openModal(`Add clothing to ${closetName(currentCloset)}`,
    [type.wrap, color.wrap, material.wrap, el("p", { class: "hint", text: where })], {
    confirmText: "Add",
    onConfirm: async () => {
      await api("clothing", { method: "POST", json: {
        type: type.input.value, color: color.input.value,
        material: material.input.value, closet_id: currentCloset.closet_id } });
      toast("Clothing added.");
      loadClothing();
    },
  });
  setTimeout(() => type.input.focus(), 0);
}
$("#add-clothing-btn").addEventListener("click", addClothing);

function editClothing(it) {
  const type = field("Type", "type", "text", it.type);
  const color = field("Color", "color", "text", it.color);
  const material = field("Material", "material", "text", it.material);
  openModal("Edit clothing", [type.wrap, color.wrap, material.wrap], {
    onConfirm: async () => {
      const r = await api(`clothing/${it.clothing_id}`, { method: "PUT", json: {
        type: type.input.value, color: color.input.value, material: material.input.value } });
      toast(r.message || "Updated.");
      loadClothing();
    },
  });
}

function pictureModal(it) {
  const body = [];
  if (it.has_image) {
    body.push(el("img", { class: "thumb", src: `/api/clothing/${it.clothing_id}/image?t=${Date.now()}` }));
  } else {
    body.push(el("p", { class: "hint", text: "No picture yet." }));
  }
  const fileInput = el("input", { type: "file", accept: ".jpg,.jpeg,.png,.gif,.webp" });
  const fileLabel = el("label", { text: "Choose an image (jpg, png, gif, webp; max 10 MB)" });
  fileLabel.appendChild(fileInput);
  body.push(fileLabel);

  const uploadBtn = el("button", { type: "button", text: it.has_image ? "Replace picture" : "Upload picture",
    onclick: () => guard(async () => {
      if (!fileInput.files.length) { toast("Pick a file first.", "err"); return; }
      const form = new FormData();
      form.append("image", fileInput.files[0]);
      const r = await api(`clothing/${it.clothing_id}/image`, { method: "POST", form });
      toast(r.message || "Saved.");
      closeModal();
      loadClothing();
    }) });
  body.push(uploadBtn);

  if (it.has_image) {
    body.push(el("button", { type: "button", class: "danger-btn", text: "Delete picture",
      onclick: () => guard(async () => {
        const r = await api(`clothing/${it.clothing_id}/image`, { method: "DELETE" });
        toast(r.message || "Deleted.");
        closeModal();
        loadClothing();
      }) }));
  }
  openModal(`Picture for ${clothingLabel(it)}`, body);
}

async function clothingClosets(it) {
  const body = [];
  const addSel = el("select", {});
  // You can't "add to" All my clothing: every item is already there.
  for (const c of state.closets) {
    if (c.is_default) continue;
    addSel.appendChild(el("option", { value: c.closet_id, text: closetName(c) }));
  }
  const addRow = el("div", { class: "row" }, [
    addSel,
    el("button", { type: "button", text: "Add to closet", onclick: () => guard(async () => {
      const r = await api(`clothing/${it.clothing_id}/closets`, { method: "POST", json: { closet_id: Number(addSel.value) } });
      toast(r.message || "Added.");
      closeModal();
      loadClothing();
    }) }),
  ]);
  body.push(el("p", { class: "hint", text: "Put this item in another closet, or remove it from one. Removing it from Default deletes it everywhere." }));
  body.push(addRow);

  const ul = el("ul", { class: "plain" });
  for (const c of state.closets) {
    ul.appendChild(el("li", {}, [
      el("span", { text: closetName(c) }),
      el("button", { class: "link", text: c.is_default ? "Delete item" : "Remove", onclick: () => removeFromCloset(it, c) }),
    ]));
  }
  body.push(ul);
  openModal(`Closets for ${clothingLabel(it)}`, body);
}

function removeFromCloset(it, c) {
  const warning = c.is_default
    ? "This deletes the item everywhere: from all closets and outfits, and its picture too."
    : "The item stays in your other closets.";
  const title = c.is_default ? `Delete ${clothingLabel(it)}?` : `Remove from ${closetName(c)}?`;
  openModal(title, [el("p", { class: "hint", text: warning })], {
    confirmText: c.is_default ? "Delete" : "Remove", confirmClass: "danger-btn",
    onConfirm: async () => {
      const r = await api(`clothing/${it.clothing_id}/closets/${c.closet_id}`, { method: "DELETE" });
      toast(r.message || "Removed.");
      loadClothing();
    },
  });
}

// ---------- Outfits ----------

async function loadOutfits() {
  if (!state.closets.length) {
    state.closets = (await api("closets")).closets;
    const def = state.closets.find((c) => c.is_default);
    state.defaultClosetId = def ? def.closet_id : null;
  }
  const { outfits } = await api("outfits");
  const list = $("#outfit-list");
  list.innerHTML = "";
  if (!outfits.length) { list.appendChild(el("li", { class: "empty", text: "No outfits yet. Create one to start stacking items." })); return; }

  for (const o of outfits) list.appendChild(outfitCard(o));
}

// One outfit as a card: a name header, a vertical stack of its items (each with a
// thumbnail box), and an inline "add another" row. Editing happens on the card.
function outfitCard(o) {
  const card = el("li", { class: "card outfit-card" });

  // Header: name + where it lives + a "..." menu for rename/delete/wear log.
  const menuBtn = el("button", { class: "outfit-menu-btn", title: "More", text: "\u22EF",
    onclick: () => outfitMenu(o) });
  const head = el("div", { class: "outfit-head" }, [
    el("div", {}, [
      el("div", { class: "outfit-name", text: o.name }),
      el("div", { class: "outfit-where", text: closetNameById(o.closet_id) }),
    ]),
    menuBtn,
  ]);
  card.appendChild(head);

  // The stack of items.
  const stack = el("div", { class: "item-stack" });
  if (!o.items.length) {
    stack.appendChild(el("div", { class: "item-empty", text: "No items yet." }));
  } else {
    for (const it of o.items) stack.appendChild(itemRow(o, it));
  }
  card.appendChild(stack);

  // The inline "+ ... add another" row.
  card.appendChild(addItemRow(o));
  return card;
}

function itemRow(o, it) {
  const box = it.has_image
    ? el("img", { class: "item-box", src: `/api/clothing/${it.clothing_id}/image`, alt: clothingLabel(it) })
    : el("div", { class: "item-box placeholder", text: "\u25A1" });
  return el("div", { class: "item-row" }, [
    box,
    el("div", { class: "item-name" }, [
      el("div", { text: `${it.color} ${it.type}` }),
      el("div", { class: "item-sub", text: it.material }),
    ]),
    el("button", { class: "item-remove", title: "Remove from outfit", text: "Remove",
      onclick: () => guard(async () => {
        await api(`outfits/${o.outfit_id}/items/${it.clothing_id}`, { method: "DELETE" });
        toast("Removed from outfit.");
        loadOutfits();
      }) }),
  ]);
}

// "+ ... add another": clicking it reveals a dropdown of items available from the
// outfit's own closet (the only items the backend allows), then adds the chosen one.
function addItemRow(o) {
  const wrap = el("div", { class: "add-item-row" });
  const trigger = el("button", { class: "add-trigger", text: "" }, [
    el("span", { class: "add-plus", text: "+" }),
    el("span", { text: "\u2026 add another" }),
  ]);
  trigger.addEventListener("click", () => guard(async () => {
    const closetClothing = (await api(`closets/${o.closet_id}/clothing`)).clothing;
    const inIds = new Set(o.items.map((i) => i.clothing_id));
    const available = closetClothing.filter((i) => !inIds.has(i.clothing_id));

    wrap.innerHTML = "";
    if (!available.length) {
      wrap.appendChild(el("div", { class: "item-empty",
        text: `Nothing left to add from ${closetNameById(o.closet_id)}.` }));
      const back = el("button", { class: "link", text: "Close", onclick: () => resetAddRow(o, wrap) });
      wrap.appendChild(back);
      return;
    }
    const sel = el("select", {});
    for (const it of available) sel.appendChild(el("option", { value: it.clothing_id, text: clothingLabel(it) }));
    const picker = el("div", { class: "add-picker" }, [
      sel,
      el("button", { type: "button", text: "Add", onclick: () => guard(async () => {
        await api(`outfits/${o.outfit_id}/items`, { method: "POST", json: { clothing_id: Number(sel.value) } });
        toast("Added to outfit.");
        loadOutfits();
      }) }),
      el("button", { type: "button", class: "secondary", text: "Cancel", onclick: () => resetAddRow(o, wrap) }),
    ]);
    wrap.appendChild(picker);
    sel.focus();
  }));
  wrap.appendChild(trigger);
  return wrap;
}

function resetAddRow(o, wrap) {
  const fresh = addItemRow(o);
  wrap.replaceWith(fresh);
}

// The "..." menu on an outfit card: rename, move, wear log, delete.
function outfitMenu(o) {
  openModal(o.name, [
    el("div", { class: "row-actions", style: "flex-direction:column; align-items:stretch; gap:0.5rem;" }, [
      el("button", { class: "secondary", text: "Rename outfit", onclick: () => { closeModal(); renameOutfit(o); } }),
      el("button", { class: "secondary", text: "Move to another closet", onclick: () => { closeModal(); moveOutfit(o); } }),
      el("button", { class: "secondary", text: "Wear log", onclick: () => { closeModal(); wearLog(o); } }),
      el("button", { class: "danger-btn", text: "Delete outfit", onclick: () => { closeModal(); deleteOutfit(o); } }),
    ]),
  ]);
}

// Move an outfit to a different closet without rebuilding it. Its items come along
// (added to the new closet if they weren't there), and its wear history is kept.
function moveOutfit(o) {
  const others = state.closets.filter((c) => c.closet_id !== o.closet_id);
  if (!others.length) { toast("You have no other closet to move it to.", "err"); return; }
  const sel = el("select", {});
  for (const c of others) sel.appendChild(el("option", { value: c.closet_id, text: closetName(c) }));
  const lbl = el("label", { text: "Move to" });
  lbl.appendChild(sel);
  openModal(`Move "${o.name}"`, [
    lbl,
    el("p", { class: "hint", text: "The outfit keeps its items and wear history. Items not already in the new closet are added to it." }),
  ], {
    confirmText: "Move",
    onConfirm: async () => {
      const r = await api(`outfits/${o.outfit_id}`, { method: "PUT", json: { closet_id: Number(sel.value) } });
      toast(r.message || "Moved.");
      loadOutfits();
    },
  });
}

function createOutfit() {
  if (!state.closets.length) { toast("Create a closet first.", "err"); return; }
  const { wrap, input } = field("Outfit name", "name");
  const closetSel = el("select", {});
  for (const c of state.closets) closetSel.appendChild(el("option", { value: c.closet_id, text: closetName(c) }));
  const closetLabel = el("label", { text: "Closet" });
  closetLabel.appendChild(closetSel);
  openModal("New outfit", [wrap, closetLabel, el("p", { class: "hint", text: "Up to 20 characters. Pick which closet the outfit draws its items from." })], {
    confirmText: "Create",
    onConfirm: async () => {
      await api("outfits", { method: "POST", json: { name: input.value, closet_id: Number(closetSel.value) } });
      toast("Outfit created.");
      loadOutfits();
    },
  });
  setTimeout(() => input.focus(), 0);
}
$("#add-outfit-btn").addEventListener("click", createOutfit);

function renameOutfit(o) {
  const { wrap, input } = field("New name", "name", "text", o.name);
  openModal(`Rename "${o.name}"`, [wrap], {
    onConfirm: async () => {
      const r = await api(`outfits/${o.outfit_id}`, { method: "PUT", json: { name: input.value } });
      toast(r.message || "Renamed.");
      loadOutfits();
    },
  });
}

function deleteOutfit(o) {
  openModal(`Delete "${o.name}"?`, [el("p", { class: "hint", text: "This also deletes its wear history." })], {
    confirmText: "Delete", confirmClass: "danger-btn",
    onConfirm: async () => {
      const r = await api(`outfits/${o.outfit_id}`, { method: "DELETE" });
      toast(r.message || "Deleted.");
      loadOutfits();
    },
  });
}

async function wearLog(o) {
  const { dates } = await api(`outfits/${o.outfit_id}/wears`);
  const body = [];

  const dateInput = el("input", { type: "date" });
  const logLabel = el("label", { text: "Log a day worn (blank = today)" });
  logLabel.appendChild(dateInput);
  body.push(logLabel);
  body.push(el("button", { type: "button", text: "Log wear", onclick: () => guard(async () => {
    await api(`outfits/${o.outfit_id}/wears`, { method: "POST", json: { date: dateInput.value } });
    toast("Wear logged.");
    closeModal();
    wearLog(o);
  }) }));

  body.push(el("div", { class: "title", text: `Worn ${dates.length} time(s)` }));
  if (dates.length) {
    const ul = el("ul", { class: "plain" });
    for (const d of dates) {
      ul.appendChild(el("li", {}, [
        el("span", { text: d }),
        el("div", {}, [
          el("button", { class: "link", text: "Change", onclick: () => changeWear(o, d) }),
          el("button", { class: "link", text: "Delete", onclick: () => deleteWear(o, d) }),
        ]),
      ]));
    }
    body.push(ul);
  }
  openModal(`${o.name}: wear history`, body);
}

function changeWear(o, oldDate) {
  const input = el("input", { type: "date", value: oldDate });
  const lbl = el("label", { text: "New date" });
  lbl.appendChild(input);
  openModal(`Change ${oldDate}`, [lbl], {
    confirmText: "Change",
    onConfirm: async () => {
      const r = await api(`outfits/${o.outfit_id}/wears`, { method: "PUT", json: { old_date: oldDate, new_date: input.value } });
      toast(r.message || "Updated.");
      closeModal();
      wearLog(o);
      return false; // we re-open the wear log ourselves
    },
  });
}

function deleteWear(o, worn) {
  openModal(`Delete ${worn}?`, [el("p", { class: "hint", text: `Removes this day from ${o.name}'s wear history.` })], {
    confirmText: "Delete", confirmClass: "danger-btn",
    onConfirm: async () => {
      const r = await api(`outfits/${o.outfit_id}/wears/${worn}`, { method: "DELETE" });
      toast(r.message || "Deleted.");
      closeModal();
      wearLog(o);
      return false; // we re-open the wear log ourselves
    },
  });
}

async function mostWorn() {
  const { stats } = await api("outfits/stats");
  const body = [];
  if (!stats.length) {
    body.push(el("p", { class: "hint", text: "You have no outfits yet." }));
  } else {
    const ul = el("ul", { class: "plain" });
    for (const s of stats) {
      const detail = s.times_worn === 0
        ? "never worn"
        : `worn ${s.times_worn} time(s), last on ${s.last_worn}`;
      ul.appendChild(el("li", {}, [el("span", { class: "title", text: s.name }), el("span", { text: detail })]));
    }
    body.push(ul);
  }
  openModal("Most worn outfits", body);
}
$("#most-worn-btn").addEventListener("click", () => guard(mostWorn));

// ---------- Account ----------

function loadAccount() {
  $("#acct-username").textContent = state.user.username;
  $("#acct-email").textContent = state.user.email;
}

$("#email-form").addEventListener("submit", (e) => {
  e.preventDefault();
  const f = e.target;
  guard(async () => {
    const r = await api("account/email", { method: "POST", json: { email: f.email.value } });
    toast(r.message || "Email updated.");
    const me = await api("me");
    if (me.user) { state.user = me.user; loadAccount(); }
    f.reset();
  });
});

$("#password-form").addEventListener("submit", (e) => {
  e.preventDefault();
  const f = e.target;
  guard(async () => {
    const r = await api("account/password", { method: "POST", json: {
      old_password: f.old_password.value, new_password: f.new_password.value } });
    toast(r.message || "Password updated.");
    f.reset();
  });
});

$("#delete-form").addEventListener("submit", (e) => {
  e.preventDefault();
  const f = e.target;
  openModal("Delete your account?", [
    el("p", { class: "hint", text: "This permanently deletes everything. There is no undo." }),
  ], {
    confirmText: "Delete forever", confirmClass: "danger-btn",
    onConfirm: async () => {
      const r = await api("account/delete", { method: "POST", json: { password: f.password.value } });
      toast(r.message || "Account deleted.");
      f.reset();
      showAuth();
    },
  });
});

// ---------- Startup ----------

(async function init() {
  try {
    const { user } = await api("me");
    if (user) enterApp(user);
    else showAuth();
  } catch (_) {
    showAuth();
  }
})();