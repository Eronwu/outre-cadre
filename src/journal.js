import { stops } from './space.js'
const storageKey = 'outrecadre:711:journal:v1'
const $ = (s) => document.querySelector(s)
const panel = $('#panel')
const nextIcon = '<svg><use href="#arrow"/></svg>'
const info =
  '按住鼠标或用手指拖动环视。靠近《蒙娜丽莎》，继续向前就能穿过画框。入画后先从画家的位置观察丽莎。点「起身探索」或直接移动，从她身旁走入河谷。画中有三处金色标记，走近后可以阅读并收录手记。'
export function journal(pause) {
  const read = new Set()
  try {
    for (const i of JSON.parse(localStorage.getItem(storageKey) || '[]')) if (stops[i]) read.add(i)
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
    const s = stops[i]
    read.add(i)
    count()
    try {
      localStorage.setItem(storageKey, JSON.stringify([...read]))
    } catch {}
    const link = s.source
      ? ' <a href="' + s.source + '" target="_blank" rel="noopener noreferrer">查看馆藏 ↗</a>'
      : ''
    show(
      s.type + '　·　' + s.label,
      s.title,
      '<p>' +
        s.text +
        '</p><small>' +
        s.note +
        link +
        '</small><button class="entry" id="to-journal">探索手记　' +
        read.size +
        ' / 3' +
        nextIcon +
        '</button>',
    )
    $('#to-journal').onclick = list
  }
  function list() {
    const rows = stops.map(
      (s, i) =>
        '<button class="entry" data-stop="' +
        i +
        '" ' +
        (read.has(i) ? '' : 'disabled') +
        '><b>0' +
        (i + 1) +
        '</b><span>' +
        s.label +
        '</span>' +
        (read.has(i) ? nextIcon : '待发现') +
        '</button>',
    )
    show(
      'PASSAGE 711　 /　 ' + read.size + ' OF 3',
      '探索手记',
      rows.join('') +
        '<small>' +
        (read.size === 3
          ? '三页手记已收齐。你可以继续漫游，或返回展厅重看画中的细节。'
          : '走近画中的金色标记，阅读后会自动记录在这台设备上。') +
        '</small>',
    )
    panel.querySelectorAll('[data-stop]').forEach((el) => (el.onclick = () => story(+el.dataset.stop)))
  }
  function help() {
    const file = document.body.dataset.download
    const download = file ? '<br><a href="' + file + '" download>下载单文件离线版</a>' : ''
    const mapping = [
      ['W A S D　/　方向键', '行走'],
      ['Shift', '快走'],
      ['T', '切换展厅视角'],
      ['拖动　/　触屏摇杆', '环视　/　行走'],
      ['E　/　回车', '入画或阅读'],
      ['B　/　Esc', '回到画前或关闭手记'],
      ['J　/　H　/　F', '手记　/　帮助　/　全屏'],
    ]
    show(
      'OUTRECADRE',
      '操作指南',
      '<p>' +
        info +
        '</p><br>' +
        mapping
          .map(([key, hint]) => '<div class="commands">' + key + '<span>' + hint + '</span></div>')
          .join('') +
        '<small>独立艺术体验。711 厅为参考复原，画中河谷为模型重建与人工设计的想象空间。<br>深度估计　DA360 Small · Depth Anything V2 Small<br>空间重建　WorldGen　/　渲染　Three.js' +
        download +
        '</small>',
    )
  }
  $('#journal').onclick = list
  $('#help').onclick = help
  $('#close-panel').onclick = () => panel.close()
  panel.onclick = (e) => {
    const r = panel.getBoundingClientRect()
    if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom)
      panel.close()
  }
  return { list, story, read, help, panel }
}
