import { t } from './locale.js'

const storageKey = 'outrecadre:711:journal:v1'
const $ = (s) => document.querySelector(s)
const panel = $('#panel')
const nextIcon = '<svg><use href="#arrow"/></svg>'
const record = 'https://collections.louvre.fr/en/ark%3A/53355/cl010062370'
const credits = 'https://github.com/Eronwu/outre-cadre/blob/main/docs/SOURCES.md'
const link = (url, label) =>
  '<a href="' + url + '" target="_blank" rel="noopener noreferrer">' + label + ' ↗</a>'

export function journal(pause) {
  const system = matchMedia('(prefers-reduced-motion: reduce)')
  const settings = ['auto', 'on', 'off']
  const choices = { motion: 'auto', scenery: 'auto' }
  for (const key of Object.keys(choices)) {
    try {
      const value = localStorage.getItem('outrecadre:' + key)
      if (settings.includes(value)) choices[key] = value
    } catch {}
  }
  const enabled = (choice) => (choice === 'auto' ? !system.matches : choice === 'on')
  const animated = () => enabled(choices.scenery)
  const sitterMoves = () => enabled(choices.motion)
  function refreshHint() {
    const hint = $('#water-hint')
    if (hint) hint.hidden = !animated()
  }
  system.addEventListener('change', refreshHint)
  const read = new Set()
  try {
    for (const i of JSON.parse(localStorage.getItem(storageKey) || '[]')) {
      if (Number.isInteger(i) && t.stories[i]) read.add(i)
    }
  } catch {
    /* Storage may be disabled. Keep this visit in memory. */
  }
  const count = () => {
    $('#count').textContent = read.size + ' / 3'
  }
  count()
  function show(eyebrow, title, body) {
    pause()
    $('#panel-content').innerHTML =
      '<div class="kicker">' + eyebrow + '</div><h2 id="panel-title">' + title + '</h2>' + body
    panel.scrollTop = 0
    if (!panel.open) panel.showModal()
    $('#close-panel').focus()
  }
  function story(i) {
    const s = t.stories[i]
    read.add(i)
    count()
    try {
      localStorage.setItem(storageKey, JSON.stringify([...read]))
    } catch {}
    show(
      s.type + '　·　' + t.labels[i],
      s.title,
      '<p>' +
        s.text +
        '</p><small>' +
        s.note +
        (i < 2 ? ' ' + link(record, t.link) : '') +
        '</small><button class="entry" id="to-journal">' +
        t.notes +
        '　' +
        read.size +
        ' / 3' +
        nextIcon +
        '</button>',
    )
    $('#to-journal').onclick = list
  }
  function list() {
    const rows = t.labels.map(
      (label, i) =>
        '<button class="entry" data-stop="' +
        i +
        '" ' +
        (read.has(i) ? '' : 'disabled') +
        '><b>0' +
        (i + 1) +
        '</b><span>' +
        label +
        '</span>' +
        (read.has(i) ? nextIcon : t.later) +
        '</button>',
    )
    show(
      'PASSAGE 711　 /　 ' + read.size + ' / 3',
      t.notes,
      rows.join('') + '<small>' + (read.size === 3 ? t.complete : t.pending) + '</small>',
    )
    panel.querySelectorAll('[data-stop]').forEach((el) => (el.onclick = () => story(+el.dataset.stop)))
  }
  function help() {
    const file = document.body.dataset.download
    const download = file ? '<br><a href="' + file + '" download>' + t.download + '</a>' : ''
    const mapping = t.commands
      .map((label, i) => '<div class="commands">' + t.keys[i] + '<span>' + label + '</span></div>')
      .join('')
    const controls = Object.keys(choices)
      .map(
        (key) =>
          '<label class="commands">' +
          t[key] +
          '<select id="' +
          key +
          '">' +
          settings
            .map((value, i) => '<option value="' + value + '">' + t.settings[i] + '</option>')
            .join('') +
          '</select></label>',
      )
      .join('')
    show(
      'OUTRECADRE',
      t.guide,
      '<p>' +
        t.description +
        '</p>' +
        controls +
        '<small id="water-hint">' +
        t.water +
        '</small><small>' +
        t.interpretation +
        '</small>' +
        mapping +
        '<small>' +
        t.independence +
        '<br>' +
        t.byline +
        '<br>Blender · Three.js · three-mesh-bvh · DA360 · Depth Anything V2 · WorldGen · ImageGen<br>' +
        link(credits, t.sources) +
        download +
        '</small>',
    )
    refreshHint()
    for (const key of Object.keys(choices)) {
      const select = $('#' + key)
      select.value = choices[key]
      select.onchange = () => {
        choices[key] = select.value
        refreshHint()
        try {
          localStorage.setItem('outrecadre:' + key, select.value)
        } catch {}
      }
    }
  }
  $('#journal').onclick = list
  $('#help').onclick = help
  $('#close-panel').onclick = () => panel.close()
  panel.onclick = (e) => {
    const r = panel.getBoundingClientRect()
    if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom)
      panel.close()
  }
  return { list, story, read, help, panel, animated, sitterMoves }
}
