import { content } from './content.js'

const $ = (s) => document.querySelector(s)
const select = $('#language')
export let t = content[select.value] || content.en

export function localize(onChange) {
  function apply() {
    const language = select.value
    t = content[language]
    document.documentElement.lang = language === 'zh' ? 'zh-CN' : language
    document.title = t.title
    const label = (selector, text) => $(selector).setAttribute('aria-label', text)
    $('#locale-code').textContent = language === 'zh' ? '中文' : language.toUpperCase()
    label('#language', t.lang)
    label('#stage', 'OutreCadre · Passage 711')
    label('#view', t.camera)
    label('#joystick', t.joystick)
    label('#journal', t.notes)
    label('#full', t.full)
    label('#help', t.guide)
    label('#close-panel', t.close)
    $('#journal span').textContent = t.notes
    $('#full').title = t.full + ' (F)'
    $('#help').title = t.guide + ' (H)'
    $('#gallery-view').title = t.commands[2] + ' (T)'
    $('#enter span').textContent = t.enter
    $('#exit span').textContent = t.exit
    $('#painter').textContent = t.painter
    $('#orbit span').textContent = t.orbit
    $('#orbit').title = t.orbit + ' (O)'
    label('#closer', t.zoomIn)
    label('#farther', t.zoomOut)
    $('#locate span').textContent = t.change[2]
    $('#move-tip').textContent = t.movement
    $('#look-tip').textContent = t.look
    const keys = language === 'fr' ? 'ZQSD' : 'WASD'
    document.querySelectorAll('#legend kbd').forEach((el, i) => (el.textContent = keys[i]))
    document.querySelectorAll('.beacon span').forEach((el, i) => (el.textContent = t.labels[i]))
    $('#toast').classList.remove('visible')
    onChange()
  }
  select.onchange = () => {
    try {
      localStorage.setItem('outrecadre:language', select.value)
    } catch {}
    if (location.protocol !== 'file:') {
      const url = new URL(location.href)
      if (url.searchParams.has('lang')) {
        url.searchParams.set('lang', select.value)
        history.replaceState(null, '', url)
      }
    }
    apply()
    select.blur()
  }
  apply()
}
