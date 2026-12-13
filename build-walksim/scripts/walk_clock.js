/* Inject only into the disposable capture browser. Keep the production bundle untouched. */
(() => {
  const cfg = __WALK_SETTINGS__
  if (window !== window.top) return
  let seconds = 0, next = 0, started = false, context = null
  const native = window.requestAnimationFrame.bind(window)
  const nativeCancel = window.cancelAnimationFrame.bind(window)
  let frames = new Map()
  window.requestAnimationFrame = f => {
    if (!started && document.querySelector(cfg.ready)) started = true
    if (!started) return native(f)
    frames.set(--next, f)
    window.walkReady = true
    return next
  }
  window.cancelAnimationFrame = id => id < 0 ? frames.delete(id) : nativeCancel(id)
  const animationTime = new WeakMap()
  window.walkTime = t => { seconds = t }
  window.walkStep = ([t,dx,dy]) => {
    seconds = t
    if (dx || dy) document.dispatchEvent(new MouseEvent('mousemove', {
      bubbles:true, movementX:dx, movementY:dy
    }))
    const queued = frames
    frames = new Map()
    for (const fn of queued.values()) fn(1000 + t * 1000)
    for (const effect of document.getAnimations()) {
      if (!animationTime.has(effect)) {
        animationTime.set(effect, t)
        effect.pause()
      }
      effect.currentTime = (t - animationTime.get(effect)) * 1000
    }
    return queued.size
  }
  if (!cfg.sound) return
  window.AudioContext = class {
    constructor() {
      if (context) throw Error('Capture supports one AudioContext')
      context = new OfflineAudioContext(2, Math.round(44100*cfg.seconds), 44100)
      return new Proxy(context, { get(obj, key) {
        if (key === 'currentTime') return seconds
        if (key === 'state') return 'running'
        if (key === 'resume') return () => Promise.resolve()
        const value = Reflect.get(obj,key,obj)
        return typeof value === 'function' ? value.bind(obj) : value
      }})
    }
  }
  window.walkAudio = async () => {
    if (!context) throw Error('No Web Audio graph started. Check input or disable sound in the route.')
    const mix = await context.startRendering()
    const data = new Int16Array(2*mix.length)
    let peak = 0
    for (let ch=0;ch<2;ch++) {
      for (let v of mix.getChannelData(ch)) peak = Math.max(peak,Math.abs(v))
    }
    if (peak < .00001) throw Error('Silent track. Check audio startup.')
    const gain = 32767*Math.min(3, .92/peak)
    for(let ch=0;ch<2;ch++) {
      const source = mix.getChannelData(ch)
      for(let i=0;i<mix.length;i++) {
        data[2*i+ch] = Math.round(source[i]*gain*Math.min(1,(mix.length-i)/22050))
      }
    }
    const bytes = new Uint8Array(data.buffer)
    let result = ''
    for(let i=0;i<bytes.length;i+=8192) result+=String.fromCharCode(...bytes.subarray(i,i+8192))
    return btoa(result)
  }
})()
