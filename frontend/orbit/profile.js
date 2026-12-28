window.renderOrbitProfile = (body, form, profile, identity, openSecurity) => {
  const node = (tag, value) => Object.assign(document.createElement(tag), {textContent: value});
  const cover = document.createElement('section');
  cover.className = 'orbit-profile-cover';
  const title = profile.full_name || identity.email || 'Your academic profile';
  const initials = node('span', title.trim().split(/[ @]+/).slice(0, 2).map(word => word[0]).join('').toUpperCase());
  initials.className = 'orbit-profile-avatar';
  const status = node('p', '');
  status.setAttribute('role', 'status');
  cover.append(initials, node('h3', title));
  if (identity.email) cover.append(node('p', identity.email + (identity.email_verified ? ' · Verified email' : '')));
  if (identity.created_at) cover.append(node('p', 'Account created ' + identity.created_at.slice(0, 10)));
  const edit = node('button', 'Edit profile');
  edit.type = 'button';
  edit.onclick = () => {form.hidden = false; form.elements.full_name.focus();};
  const security = node('button', 'Security and privacy');
  security.type = 'button';
  security.onclick = openSecurity;
  cover.append(edit, security, status);
  body.prepend(cover);
  form.hidden = true;

  const fields = document.createElement('dl');
  for (const [key, label] of Object.entries({
    institution:'Institution', department:'Department', subject:'Specialization', designation:'Designation',
    orcid:'ORCID', biography:'Academic biography', research_interests:'Research interests',
  })) {
    if (profile[key]) fields.append(node('dt', label), node('dd', profile[key]));
  }
  if (fields.children.length) cover.after(fields);
  if (!fields.children.length) cover.after(node('p', 'Add your academic details using Edit profile.'));
  const activity = node('p', 'Loading research activity…');
  cover.append(activity);
  fetch('/api/account/usage').then(async response => {
    if (!response.ok) throw new Error();
    const {summary} = await response.json();
    const parts = [];
    if (summary?.research_sessions != null) parts.push(`${summary.research_sessions} recorded sessions`);
    if (summary?.successful_reports != null) parts.push(`${summary.successful_reports} successful reports`);
    activity.textContent = parts.filter(Boolean).join(' · ') || 'Research activity are unavailable.';
  }).catch(() => {activity.textContent = 'Research activity are temporarily unavailable.';});

  if (!Object.hasOwn(profile, 'orcid')) return;
  const image = document.createElement('img');
  image.className = initials.className;
  image.alt = 'Academic profile photo';
  const show = () => {
    image.onload = () => { if (initials.isConnected) initials.replaceWith(image); };
    image.src = '/api/account/profile/photo?' + Date.now();
  };
  show();
  const input = document.createElement('input');
  input.type = 'file';
  input.accept = 'image/jpeg,image/png,image/webp';
  const label = node('label', 'Upload profile photo (up to 2 MiB)');
  label.append(input);
  input.onchange = async () => {
    const [file] = input.files;
    if (!file) return;
    if (file.size > 2097152) { status.textContent = 'Choose an image up to 2 MiB.'; return; }
    input.disabled = true;
    status.textContent = 'Uploading profile photo…';
    try {
      const result = await fetch('/api/account/profile/photo', {method:'PUT', body:file});
      if (!result.ok) throw new Error();
      status.textContent = 'Profile photo saved.';
      show();
    } catch {
      status.textContent = 'Photo could not be saved. Check the format and try again.';
    } finally {
      input.disabled = false;
      input.value = '';
    }
  };
  cover.append(label);
};
