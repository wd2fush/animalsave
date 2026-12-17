/* PawHaven 公共前端逻辑：统一请求、弹窗表单、局部刷新、搜索分页。 */
(function () {
  "use strict";

  function qs(selector, root) {
    return (root || document).querySelector(selector);
  }

  function getCookie(name) {
    const parts = document.cookie.split(";");
    for (const part of parts) {
      const item = part.trim();
      if (item.startsWith(name + "=")) {
        return decodeURIComponent(item.slice(name.length + 1));
      }
    }
    return "";
  }

  function escapeHtml(value) {
    return String(value)
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;")
      .replaceAll("'", "&#39;");
  }

  function showToast(message, type) {
    const container = qs("#toastContainer");
    if (!container) return;
    const toast = document.createElement("div");
    toast.className = "toast toast-" + (type || "success");
    toast.textContent = message || "操作完成";
    container.appendChild(toast);
    setTimeout(function () {
      toast.classList.add("toast-out");
      setTimeout(function () { toast.remove(); }, 300);
    }, 2600);
  }

  function clearErrors(root) {
    (root || document).querySelectorAll(".field-error").forEach(function (node) {
      node.innerHTML = "";
    });
    (root || document).querySelectorAll(".has-error").forEach(function (node) {
      node.classList.remove("has-error");
    });
  }

  function renderErrors(errors, root) {
    const scope = root || document;
    Object.entries(errors || {}).forEach(function (entry) {
      const field = entry[0];
      const messages = entry[1] || [];
      const target = scope.querySelector('.field-error[data-field="' + field + '"]');
      if (target) {
        target.innerHTML = messages.map(function (message) {
          return "<span>" + escapeHtml(message) + "</span>";
        }).join("");
      }
      const input = scope.querySelector('[name="' + field + '"]');
      if (input && input.closest(".form-field")) {
        input.closest(".form-field").classList.add("has-error");
      }
    });
  }

  async function request(url, options) {
    const opts = options || {};
    const headers = new Headers(opts.headers || {});
    headers.set("X-Requested-With", "XMLHttpRequest");
    headers.set("X-CSRFToken", getCookie("csrftoken"));
    let body = opts.body;
    if (body && !(body instanceof FormData) && typeof body === "object") {
      headers.set("Content-Type", "application/json");
      body = JSON.stringify(body);
    }
    const response = await fetch(url, Object.assign({}, opts, { headers: headers, body: body, credentials: "same-origin" }));
    let data = {};
    try {
      data = await response.json();
    } catch (error) {
      data = { error: "服务器返回格式异常" };
    }
    if (response.status === 401) {
      showToast(data.error || "登录已失效，请重新登录", "error");
      setTimeout(function () {
        location.href = "/login/?next=" + encodeURIComponent(location.pathname + location.search);
      }, 700);
      throw new Error(data.error || "未登录");
    }
    if (!response.ok || !data.status) {
      renderErrors(data.errors, opts.errorRoot || document);
      showToast(data.error || "请求失败", "error");
      throw new Error(data.error || "请求失败");
    }
    return data;
  }

  window.apiRequest = request;

  function saveBase() {
    if (location.pathname.indexOf("/species/") === 0) return "/species/save/";
    if (location.pathname.indexOf("/animals/") === 0) return "/animals/save/";
    if (location.pathname.indexOf("/adoptions/") === 0) return "/adoptions/save/";
    return "";
  }

  function deleteBase() {
    return saveBase().replace("/save/", "/delete/");
  }

  function loadRows() {
    const node = qs("#rows-data");
    if (!node) return {};
    try {
      return JSON.parse(node.textContent) || {};
    } catch (error) {
      return {};
    }
  }

  function setField(form, name, value) {
    const input = form.elements[name];
    if (!input || input.type === "file") return;
    input.value = value === null || value === undefined ? "" : value;
  }

  function updateImagePreview(form, record) {
    const input = form.elements["image"];
    if (!input) return;
    let preview = qs("#imagePreview", form);
    if (!preview) {
      preview = document.createElement("img");
      preview.id = "imagePreview";
      preview.className = "form-image-preview";
      preview.alt = "当前照片预览";
      input.closest(".form-field").appendChild(preview);
    }
    if (record && record.image) {
      preview.src = record.image;
      preview.hidden = false;
    } else {
      preview.removeAttribute("src");
      preview.hidden = true;
    }
  }

  function openModal(title, saveUrl, record) {
    const modal = qs("#commonModal");
    const form = qs("#modalForm");
    if (!modal || !form) return;
    clearErrors(form);
    form.reset();
    form.dataset.saveUrl = saveUrl || "";
    qs("#modalTitle").textContent = title || "编辑";
    if (record) {
      Object.keys(record).forEach(function (key) {
        setField(form, key, record[key]);
      });
    }
    // 普通用户的状态/接走日期是只读文本，没有 input，需要单独回填展示值
    const statusDisplay = qs("#id_status_display", form);
    if (statusDisplay) {
      statusDisplay.textContent = record && record.status_display ? record.status_display : "待审核";
    }
    const adoptedDisplay = qs("#id_adopted_date_display", form);
    if (adoptedDisplay) {
      adoptedDisplay.textContent = record && record.adopted_date ? record.adopted_date : "—";
    }
    updateImagePreview(form, record);
    modal.hidden = false;
    const firstInput = form.querySelector("input:not([type=hidden]):not([type=file]):not(:disabled), select:not(:disabled), textarea:not(:disabled)");
    if (firstInput) firstInput.focus({ preventScroll: true });
  }

  function closeModal() {
    const modal = qs("#commonModal");
    if (modal) modal.hidden = true;
  }

  function openImport() {
    const modal = qs("#importModal");
    if (!modal) return;
    clearErrors(qs("#importForm"));
    qs("#importForm").reset();
    modal.hidden = false;
  }

  function closeImport() {
    const modal = qs("#importModal");
    if (modal) modal.hidden = true;
  }

  // 点击弹窗外的遮罩或按 Esc 关闭弹窗，避免遮罩挡住页面按钮
  document.addEventListener("click", function (event) {
    if (event.target.classList && event.target.classList.contains("modal-overlay")) {
      event.target.hidden = true;
    }
  });
  document.addEventListener("keydown", function (event) {
    if (event.key !== "Escape") return;
    const common = qs("#commonModal");
    const importing = qs("#importModal");
    if (common) common.hidden = true;
    if (importing) importing.hidden = true;
  });

  async function refreshList() {
    const container = qs("#listContainer");
    if (!container) return;
    const response = await fetch(location.href, {
      headers: { "X-Requested-With": "XMLHttpRequest" },
      credentials: "same-origin",
    });
    if (response.status === 401) {
      location.href = "/login/?next=" + encodeURIComponent(location.pathname + location.search);
      return;
    }
    const html = await response.text();
    const doc = new DOMParser().parseFromString(html, "text/html");
    const next = doc.querySelector("#listContainer");
    if (next) {
      container.innerHTML = next.innerHTML;
      syncBatchState();
    }
  }

  function refreshCaptcha() {
    const image = qs("#captchaImage");
    if (image) image.src = "/captcha/?t=" + Date.now();
  }

  // ---------- 批量删除 ----------
  function selectedIds() {
    return Array.from(document.querySelectorAll(".row-check:checked")).map(function (box) {
      return box.value;
    });
  }

  function syncBatchState() {
    const button = qs(".batch-delete-btn");
    if (!button) return;
    const boxes = Array.from(document.querySelectorAll(".row-check"));
    const checkedCount = boxes.filter(function (box) { return box.checked; }).length;
    button.disabled = checkedCount === 0;
    const countNode = qs(".batch-count", button);
    if (countNode) countNode.textContent = checkedCount;
    const clearButton = qs(".batch-clear-btn");
    if (clearButton) clearButton.disabled = checkedCount === 0;

    const all = qs(".check-all");
    if (all) {
      all.checked = boxes.length > 0 && checkedCount === boxes.length;
      all.indeterminate = checkedCount > 0 && checkedCount < boxes.length;
    }
    boxes.forEach(function (box) {
      const row = box.closest("tr");
      if (row) row.classList.toggle("row-selected", box.checked);
    });
  }

  async function batchDelete(button) {
    const ids = selectedIds();
    if (!ids.length) return;
    const label = button.dataset.label || "记录";
    let extra = "";
    if (location.pathname.indexOf("/species/") === 0) {
      extra = "\n注意：删除种类会同时删除该种类下的所有动物档案及领养申请。";
    } else if (location.pathname.indexOf("/animals/") === 0) {
      extra = "\n注意：删除动物档案会同时删除相关领养申请。";
    }
    if (!window.confirm("确定删除选中的 " + ids.length + " 条" + label + "吗？此操作不可撤销。" + extra)) return;
    button.disabled = true;
    const body = new FormData();
    ids.forEach(function (id) { body.append("ids", id); });
    try {
      const data = await request(button.dataset.batchUrl, { method: "POST", body: body });
      showToast(data.message || "批量删除成功");
      await refreshList();
      syncBatchState();
    } catch (error) {
      // 错误提示已在 request 中显示
      button.disabled = false;
    }
  }

  document.addEventListener("click", async function (event) {
    const trigger = event.target.closest("[data-action]");

    if (event.target.closest("#refreshCaptcha") || event.target.closest("#captchaImage")) {
      refreshCaptcha();
      return;
    }

    // 复选框本身没有 data-action，需要在 trigger 判空前处理
    if (event.target.matches(".check-all")) {
      const checked = event.target.checked;
      document.querySelectorAll(".row-check").forEach(function (box) {
        box.checked = checked;
      });
      syncBatchState();
      return;
    }
    if (event.target.matches(".row-check")) {
      syncBatchState();
      return;
    }

    if (!trigger) {
      const pageLink = event.target.closest("[data-page-url]");
      if (pageLink) {
        event.preventDefault();
        history.pushState(null, "", pageLink.dataset.pageUrl);
        await refreshList();
      }
      return;
    }

    const action = trigger.dataset.action;
    if (action === "clear-selection") {
      event.preventDefault();
      document.querySelectorAll(".row-check, .check-all").forEach(function (box) {
        box.checked = false;
        box.indeterminate = false;
      });
      syncBatchState();
      return;
    }
    if (action === "batch-delete") {
      event.preventDefault();
      await batchDelete(trigger);
      return;
    }
    if (action === "open-modal") {
      event.preventDefault();
      loadRows();
      openModal(trigger.dataset.title, trigger.dataset.saveUrl, null);
      return;
    }
    if (action === "edit-row") {
      const rows = loadRows();
      const record = rows[trigger.dataset.id];
      if (!record) return;
      openModal("编辑", saveBase() + trigger.dataset.id + "/", record);
      return;
    }
    if (action === "delete-row") {
      const name = trigger.dataset.name || "该记录";
      if (!window.confirm("确定删除「" + name + "」吗？此操作不可撤销。")) return;
      try {
        const data = await request(deleteBase() + trigger.dataset.id + "/", { method: "POST" });
        showToast(data.message || "删除成功");
        await refreshList();
      } catch (error) {
        // 错误提示已在 request 中显示
      }
      return;
    }
    if (action === "close-modal") {
      closeModal();
      return;
    }
    if (action === "open-import") {
      openImport();
      return;
    }
    if (action === "close-import") {
      closeImport();
    }
  });

  document.addEventListener("submit", async function (event) {
    const form = event.target;

    if (form.id === "loginForm") {
      event.preventDefault();
      clearErrors(form);
      const button = qs("#loginSubmit");
      button.disabled = true;
      try {
        const data = await request("/login/", { method: "POST", body: new FormData(form), errorRoot: form });
        showToast(data.message || "登录成功");
        location.href = data.data.redirect || "/dashboard/";
      } catch (error) {
        refreshCaptcha();
        if (String(error.message || "").indexOf("账号不存在") !== -1) {
          const usernameError = form.querySelector('.field-error[data-field="username"]');
          if (usernameError) {
            usernameError.innerHTML = '<span>该账号不存在，<a href="/register/">立即注册</a></span>';
            const field = usernameError.closest(".form-field");
            if (field) field.classList.add("has-error");
          }
        }
      } finally {
        button.disabled = false;
      }
      return;
    }

    if (form.id === "registerForm") {
      event.preventDefault();
      clearErrors(form);
      const button = qs("#registerSubmit");
      button.disabled = true;
      try {
        const data = await request("/register/", { method: "POST", body: new FormData(form), errorRoot: form });
        showToast(data.message || "注册成功");
        location.href = data.data.redirect || "/dashboard/";
      } catch (error) {
        refreshCaptcha();
      } finally {
        button.disabled = false;
      }
      return;
    }

    if (form.id === "modalForm") {
      event.preventDefault();
      clearErrors(form);
      const button = qs("#modalSubmit");
      button.disabled = true;
      try {
        const data = await request(form.dataset.saveUrl, { method: "POST", body: new FormData(form), errorRoot: form });
        closeModal();
        showToast(data.message || "保存成功");
        await refreshList();
        if (!qs("#listContainer")) location.reload();
      } catch (error) {
        // 保留弹窗并展示字段错误
      } finally {
        button.disabled = false;
      }
      return;
    }

    if (form.id === "importForm") {
      event.preventDefault();
      clearErrors(form);
      const button = form.querySelector('button[type="submit"]');
      button.disabled = true;
      try {
        const importUrl = form.dataset.importUrl || "/animals/import/";
        const data = await request(importUrl, { method: "POST", body: new FormData(form), errorRoot: form });
        closeImport();
        showToast(data.message || "导入完成");
        await refreshList();
      } catch (error) {
        // 保留弹窗
      } finally {
        button.disabled = false;
      }
      return;
    }

    if (form.matches('[data-role="search-form"]')) {
      event.preventDefault();
      const params = new URLSearchParams();
      new FormData(form).forEach(function (value, key) {
        if (String(value).trim()) params.set(key, String(value).trim());
      });
      const query = params.toString();
      history.pushState(null, "", location.pathname + (query ? "?" + query : ""));
      await refreshList();
    }
  });

  window.addEventListener("popstate", function () { refreshList(); });
  syncBatchState();
})();
