"""Record a compatible local WebGL walking game. Requires PyAV 17+, numpy, Pillow, Playwright."""
import argparse
import base64
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import av
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

def check(test, message):
    if not test:
        raise ValueError(message)

def motion(schedule, t):
    x = y = 0
    for start, end, dx, dy in schedule:
        check(end > start, "Look intervals must have positive duration")
        u = max(0, min(1, (t-start)/(end-start)))
        ease = u*u*(3-2*u)
        x += dx*ease
        y += dy*ease
    return round(x), round(y)

def capture(args, cfg, scratch):
    fps, secs = cfg["fps"], cfg["seconds"]
    w,h = (int(v) for v in args.size.split("x"))
    check(320 <= w <= 3840 and 180 <= h <= 2160 and not w%2 and not h%2, "Use even width and height")
    check(isinstance(fps,int) and 20 <= fps <= 60 and 1 <= secs <= 90, "Supported range: 20..60 fps and 1..90 seconds")
    count = round(secs*fps)
    check(abs(count - secs*fps)<1e-6, "Duration must be a whole number of frames")
    keys = {}
    for at, action, key in cfg["keyboard"]:
        check(action in ("down","up") and key.lower() in {"w","a","s","d","shift"}, "Expected down/up and WASD or Shift")
        index = round(at*fps)
        check(0 <= index < count, "Key event outside the clip")
        keys.setdefault(index,[]).append((action,key))
    check(keys, "Supply at least one movement key")
    hud = {round(at*fps):(lo,hi) for at,lo,hi in cfg.get("hudChecks",[])}
    check(all(0 <= k < count for k in hud), "HUD check outside the clip")
    hooks = Path(__file__).with_name("walk_clock.js").read_text(encoding="utf-8")
    hooks = hooks.replace("__WALK_SETTINGS__", json.dumps({k:cfg[k] for k in ("ready","seconds","sound")}))
    errors = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel=args.channel, headless=True, args=["--enable-webgl"])
        page = browser.new_page(viewport={"width":w,"height":h}, offline=True)
        page.on("pageerror",lambda exc:errors.append(str(exc)[:350]))
        page.on("console",lambda m:errors.append(m.text[:350]) if m.type=="error" else None)
        page.add_init_script(script=hooks)
        page.goto(args.html.resolve(strict=True).as_uri())
        page.wait_for_function("window.walkReady===true", polling=100, timeout=30000)
        page.evaluate("document.fonts.ready.then(()=>true)")
        cdp = page.context.new_cdp_session(page)
        # Settle loading transitions before frame zero.
        for t in [-.95,-.05]:
            page.evaluate("v=>window.walkStep(v)",[t,0,0])
        x=y=0
        with av.open(str(scratch/"walk.mp4"),"w") as out:
            v=out.add_stream("libx264",rate=fps)
            v.width=w
            v.height=h
            v.pix_fmt="yuv420p"
            v.options={"crf":"16","preset":"fast"}
            for k in range(count):
                t=k/fps
                if k in keys:
                    page.evaluate("t=>window.walkTime(t)",t)
                    for action,key in keys[k]:
                        getattr(page.keyboard,action)(key)
                    if k==min(keys) and cfg.get("requireLock"):
                        page.wait_for_function("!!document.pointerLockElement",polling=50,timeout=3000)
                nx,ny = motion(cfg.get("look",[]),t)
                active = page.evaluate("v=>window.walkStep(v)",[t,nx-x,ny-y])
                check(active, f"Game loop stopped at frame {k}")
                x,y=nx,ny
                if errors:
                    raise RuntimeError(errors[0])
                if k in hud:
                    lo,hi=hud[k]
                    opacity=page.evaluate("s=>Number(getComputedStyle(document.querySelector(s)).opacity)",cfg["hud"])
                    check(lo-1e-4<=opacity<=hi+1e-4,f"Unexpected HUD at frame {k}: {opacity}")
                shot=cdp.send("Page.captureScreenshot",{"format":"jpeg","quality":96,"fromSurface":True})
                with Image.open(io.BytesIO(base64.b64decode(shot["data"]))) as src:
                    check(src.size==(w,h),"Unexpected browser pixel ratio")
                    frame=av.VideoFrame.from_image(src)
                frame.pts=k
                for pkt in v.encode(frame):
                    out.mux(pkt)
                if k%fps==0:
                    print(f"Frame {k+1}/{count}", flush=True)
            for pkt in v.encode():
                out.mux(pkt)
        track=None
        if cfg["sound"]:
            track=np.frombuffer(base64.b64decode(page.evaluate("window.walkAudio()")),dtype="<i2")
            check(track.size==round(44100*secs)*2,"Unexpected audio duration")
        browser.close()
    return track,count

def finish(folder,track,count,fps):
    ready=folder/"ready.mp4"
    with av.open(str(folder/"walk.mp4")) as src, av.open(str(ready),"w",options={"movflags":"+faststart"}) as dest:
        vs=src.streams.video[0]
        video=dest.add_stream_from_template(vs)
        if track is not None:
            audio=dest.add_stream("aac",rate=44100)
            audio.layout="stereo"
            audio.bit_rate=192000
            cursor=0
        for packet in src.demux(vs):
            if packet.dts is None:
                continue
            until=round((float(packet.pts*packet.time_base)+1/fps)*44100)
            packet.stream=video
            dest.mux(packet)
            if track is not None:
                while cursor < min(track.size//2,until):
                    data=track[2*cursor:2*cursor+2048].reshape(1,-1)
                    frame=av.AudioFrame.from_ndarray(data,format="s16",layout="stereo")
                    frame.sample_rate=44100
                    frame.pts=cursor
                    cursor+=frame.samples
                    for pkt in audio.encode(frame):
                        dest.mux(pkt)
        if track is not None:
            check(cursor==track.size//2,"Audio shorter than expected")
            for pkt in audio.encode():
                dest.mux(pkt)
    with av.open(str(ready)) as src:
        n=0
        for frame in src.decode(video=0):
            check(abs(frame.time-n/fps)<.001, f"Timing error at frame {n}")
            n+=1
        check(n==count and abs(src.duration/av.time_base-count/fps)<.06,"Unexpected length")
    if track is not None:
        with av.open(str(ready)) as src:
            check(sum(f.samples for f in src.decode(audio=0))>=len(track)//2-1,"Truncated audio")
    return ready

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("html",type=Path)
    cli.add_argument("route",type=Path)
    cli.add_argument("output",type=Path)
    cli.add_argument("--size",default="1920x1080")
    cli.add_argument("--channel",choices=["chrome","msedge"],help="Otherwise use Playwright Chromium")
    args=cli.parse_args()
    cfg=json.loads(args.route.read_text(encoding="utf-8-sig"))
    check(args.output.suffix.lower()==".mp4" and not args.output.exists(),"Use a new .mp4 path")
    args.output.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=args.output.parent) as tmp:
        folder=Path(tmp)
        track,count=capture(args,cfg,folder)
        ready=finish(folder,track,count,cfg["fps"])
        with ready.open("rb") as source, args.output.open("xb") as target:
            import shutil
            shutil.copyfileobj(source,target)
    print(f"Verified {count} frames at {cfg['fps']} fps")

if __name__=="__main__":
    main()
