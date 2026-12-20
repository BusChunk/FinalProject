(() => {
  const csrfToken = () => {
    const meta = document.querySelector('meta[name="csrf-token"]');
    const input = document.querySelector('input[name="csrfmiddlewaretoken"]');
    return (meta && meta.content && meta.content !== 'NOTPROVIDED' && meta.content) || (input && input.value) || '';
  };

  const showToast = (text) => {
    document.querySelectorAll('.toast').forEach((item) => item.remove());
    const toast = document.createElement('div');
    toast.className = 'toast';
    toast.setAttribute('role', 'status');
    toast.textContent = text;
    document.body.appendChild(toast);
    window.setTimeout(() => toast.remove(), 3500);
  };

  const post = async (url, data = new FormData()) => {
    if (!(data instanceof FormData)) {
      const formData = new FormData();
      Object.entries(data).forEach(([key, value]) => formData.append(key, value));
      data = formData;
    }
    if (!data.has('csrfmiddlewaretoken')) data.append('csrfmiddlewaretoken', csrfToken());
    const response = await fetch(url, {
      method: 'POST',
      body: data,
      credentials: 'same-origin',
      headers: {'X-Requested-With': 'XMLHttpRequest', 'Accept': 'application/json'},
    });
    const contentType = response.headers.get('content-type') || '';
    if (!contentType.includes('application/json')) {
      if (response.redirected) window.location.href = response.url;
      throw new Error('Сервер вернул неожиданный ответ. Возможно, вам нужно войти заново.');
    }
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || 'Не удалось выполнить действие.');
    return result;
  };

  document.querySelectorAll('[data-favorite-url]').forEach((button) => {
    button.addEventListener('click', async () => {
      button.disabled = true;
      try {
        const result = await post(button.dataset.favoriteUrl);
        button.dataset.favorited = String(result.favorited);
        button.classList.toggle('is-active', result.favorited);
        button.setAttribute('aria-label', result.favorited ? 'Удалить из избранного' : 'Добавить в избранное');
        showToast(result.favorited ? 'Проект добавлен в избранное' : 'Проект удалён из избранного');
      } catch (error) { showToast(error.message); }
      finally { button.disabled = false; }
    });
  });

  document.querySelectorAll('[data-participate-url]').forEach((button) => {
    button.addEventListener('click', async () => {
      button.disabled = true;
      try {
        const result = await post(button.dataset.participateUrl);
        button.dataset.participated = String(result.participated);
        button.textContent = result.participated ? 'Отказаться от участия' : 'Присоединиться к проекту';
        button.classList.toggle('button-primary', !result.participated);
        button.classList.toggle('button-ghost', result.participated);
        showToast(result.participated ? 'Вы стали участником проекта' : 'Вы отказались от участия');
      } catch (error) { showToast(error.message); }
      finally { button.disabled = false; }
    });
  });

  document.querySelectorAll('[data-complete-url]').forEach((button) => {
    button.addEventListener('click', async () => {
      if (!window.confirm('Завершить этот проект?')) return;
      button.disabled = true;
      try {
        await post(button.dataset.completeUrl);
        button.remove();
        document.querySelectorAll('.status-closed, .status-open').forEach((status) => {
          status.textContent = 'Закрыт';
          status.classList.remove('status-open');
          status.classList.add('status-closed');
        });
        showToast('Проект завершён');
      } catch (error) { showToast(error.message); button.disabled = false; }
    });
  });

  document.querySelectorAll('[data-share-url]').forEach((button) => {
    button.addEventListener('click', async () => {
      const url = button.dataset.shareUrl;
      try {
        if (navigator.clipboard && window.isSecureContext) await navigator.clipboard.writeText(url);
        else {
          const field = document.createElement('textarea');
          field.value = url;
          field.style.position = 'fixed';
          field.style.opacity = '0';
          document.body.appendChild(field);
          field.select();
          document.execCommand('copy');
          field.remove();
        }
        showToast('Ссылка скопирована');
      } catch (error) { window.prompt('Скопируйте ссылку:', url); }
    });
  });

  document.querySelectorAll('a[data-method="post"]').forEach((link) => {
    link.addEventListener('click', (event) => {
      event.preventDefault();
      if (link.dataset.confirm && !window.confirm(link.dataset.confirm)) return;
      const form = document.createElement('form');
      form.method = 'post';
      form.action = link.href;
      const token = document.createElement('input');
      token.type = 'hidden';
      token.name = 'csrfmiddlewaretoken';
      token.value = csrfToken();
      form.appendChild(token);
      document.body.appendChild(form);
      form.submit();
    });
  });

  window.TeamFinder = {post, showToast, csrfToken};
})();
