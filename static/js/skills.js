(() => {
  const csrfToken = () => window.TeamFinder ? window.TeamFinder.csrfToken() : (document.querySelector('meta[name="csrf-token"]')?.content || '');
  const notify = (text) => window.TeamFinder ? window.TeamFinder.showToast(text) : window.alert(text);

  document.querySelectorAll('[data-skill-manager]').forEach((manager) => {
    const canManage = manager.dataset.canManage === 'true';
    const tags = manager.querySelector('.skill-tags');
    const addArea = manager.querySelector('.skill-add-area');
    const toggle = manager.querySelector('.add-skill-toggle');
    const input = manager.querySelector('.skill-input');
    const results = manager.querySelector('.autocomplete-results');
    const save = manager.querySelector('.save-skill');
    const cancel = manager.querySelector('.cancel-skill');
    const errorLabel = manager.querySelector('.skill-error');
    let selectedSkill = null;
    let searchTimer = null;
    let searchController = null;

    const showError = (message) => {
      errorLabel.textContent = message || '';
      errorLabel.hidden = !message;
    };

    const closeResults = () => { results.hidden = true; results.innerHTML = ''; };
    const chooseSkill = (skill) => {
      selectedSkill = skill;
      // For the "create" option keep the typed name in the input.
      if (skill) input.value = skill.name;
      closeResults();
    };

    const renderResults = (items, query) => {
      results.innerHTML = '';
      items.forEach((skill) => {
        const option = document.createElement('button');
        option.type = 'button';
        option.className = 'autocomplete-option';
        option.textContent = skill.name;
        option.addEventListener('click', () => chooseSkill(skill));
        results.appendChild(option);
      });
      const exact = items.some((skill) => skill.name === query);
      if (query && !exact) {
        const option = document.createElement('button');
        option.type = 'button';
        option.className = 'autocomplete-option create-option';
        option.textContent = `Создать «${query}»`;
        option.addEventListener('click', () => chooseSkill(null));
        results.appendChild(option);
      }
      results.hidden = results.children.length === 0;
    };

    const search = async () => {
      const query = input.value.trim();
      showError('');
      if (!query) { closeResults(); return; }
      if (searchController) searchController.abort();
      searchController = new AbortController();
      try {
        const url = new URL(manager.dataset.searchUrl, window.location.origin);
        url.searchParams.set('q', query);
        const response = await fetch(url, {headers: {'Accept': 'application/json'}, signal: searchController.signal});
        if (!response.ok) throw new Error('Не удалось загрузить подсказки.');
        const items = await response.json();
        if (input.value.trim() === query) renderResults(items, query);
      } catch (error) {
        if (error.name !== 'AbortError') closeResults();
      }
    };

    if (toggle && addArea) {
      toggle.addEventListener('click', () => {
        addArea.hidden = false;
        toggle.hidden = true;
        input.focus();
      });
    }
    if (cancel) cancel.addEventListener('click', () => {
      addArea.hidden = true;
      if (toggle) toggle.hidden = false;
      input.value = '';
      selectedSkill = null;
      closeResults();
      showError('');
    });
    if (input) {
      input.addEventListener('input', () => {
        selectedSkill = null;
        window.clearTimeout(searchTimer);
        searchTimer = window.setTimeout(search, 250);
      });
      input.addEventListener('keydown', (event) => {
        if (event.key === 'Escape') { closeResults(); input.blur(); }
        if (event.key === 'Enter') { event.preventDefault(); if (save) save.click(); }
      });
      input.addEventListener('blur', () => window.setTimeout(closeResults, 150));
    }

    if (save && canManage) save.addEventListener('click', async () => {
      const name = input.value.trim();
      if (!name && !selectedSkill) { showError('Введите название навыка.'); return; }
      save.disabled = true;
      showError('');
      const data = new FormData();
      data.append('csrfmiddlewaretoken', csrfToken());
      if (selectedSkill) data.append('skill_id', selectedSkill.id);
      else data.append('name', name);
      try {
        const result = await window.TeamFinder.post(manager.dataset.addUrl, data);
        if (result.added) {
          const empty = tags.querySelector('.empty-skills');
          if (empty) empty.remove();
          const tag = document.createElement('span');
          tag.className = 'skill-tag';
          tag.dataset.skillId = result.skill_id;
          tag.append(document.createTextNode(result.added && selectedSkill ? selectedSkill.name : name));
          if (canManage) {
            const remove = document.createElement('button');
            remove.type = 'button';
            remove.className = 'remove-skill';
            remove.dataset.skillId = result.skill_id;
            remove.setAttribute('aria-label', 'Удалить навык');
            remove.textContent = '×';
            tag.appendChild(remove);
          }
          tags.appendChild(tag);
          notify(result.created ? 'Навык создан и добавлен' : 'Навык добавлен');
        } else notify('Этот навык уже добавлен');
        input.value = '';
        selectedSkill = null;
        closeResults();
        addArea.hidden = true;
        if (toggle) toggle.hidden = false;
      } catch (error) { showError(error.message); }
      finally { save.disabled = false; }
    });

    tags.addEventListener('click', async (event) => {
      const button = event.target.closest('.remove-skill');
      if (!button || !canManage) return;
      const skillId = button.dataset.skillId;
      const tag = button.closest('.skill-tag');
      const name = tag ? tag.textContent.replace('×', '').trim() : 'навык';
      button.disabled = true;
      const data = new FormData();
      data.append('csrfmiddlewaretoken', csrfToken());
      const url = manager.dataset.removeUrlBase.replace('/0/remove', `/${skillId}/remove`);
      try {
        await window.TeamFinder.post(url, data);
        if (tag) tag.remove();
        if (!tags.querySelector('.skill-tag')) {
          const empty = document.createElement('span');
          empty.className = 'muted empty-skills';
          empty.textContent = 'Навыки пока не добавлены';
          tags.appendChild(empty);
        }
        notify(`Навык «${name}» удалён`);
      } catch (error) { showError(error.message); button.disabled = false; }
    });
  });
})();
