-- BettaGlow 0.2.1. Deskworlds poses, live movement and feeding.
local dir=assert(app.current().entry:match("^(.*)/[^/]+$"))
math.randomseed(tmr.now()&0x7fffffff)
local fish=dofile(dir.."/swim.lua").new()
local mic=dofile(dir.."/rms.lua")
local floor,min,max=math.floor,math.min,math.max
local function valid(c)
  return type(c)=="table" and (c.color=="reef" or c.color=="pink")
    and type(c.sound)=="number" and c.sound%1==0 and c.sound>=0 and c.sound<=3
    and type(c.portion)=="number" and c.portion%1==0 and c.portion>=1 and c.portion<=8
end
local function decode(body)
  if body then
    local ok,c=pcall(sjson.decode,body)
    if ok and valid(c) then return {color=c.color,sound=c.sound,portion=c.portion} end
  end
end
local cfgpath=dir.."/settings.json"
local cfg=decode(file.getcontents(cfgpath)) or {color="reef",sound=2,portion=3}
local screen=lv_scr_act()
lv_obj_clean(screen)
lv_obj_clear_flag(screen,LV_OBJ_FLAG_SCROLLABLE)
lv_obj_set_style_bg_color(screen,0,0)
lv_obj_set_style_bg_opa(screen,255,0)
local canvas=assert(lv_canvas_create(screen,320,240,LV_IMG_CF_TRUE_COLOR))
lv_obj_set_pos(canvas,0,0)
local timer=tmr.create()
local fd,index,cache,cached,offset,color
local function palette(name)
  if fd then fd:close() end
  cache,cached,offset={},0,144*16
  if collectgarbage then collectgarbage("collect") end
  fd=assert(file.open(dir.."/"..name..".pack","r"))
  index=assert(fd:read(offset))
  color=name
end
local function pose(id)
  local at,n,dx,dy,w,h,nx,ny=string.unpack("<I4I4i2i2I1I1i1i1",index,1+(id-1)*16)
  local pixels=cache[id]
  if not pixels then
    if offset~=at then assert(fd:seek("set",at)==at) end
    pixels=assert(zlib.inflate(assert(fd:read(n))))
    assert(#pixels==w*h*2)
    offset=at+n
    cache[id]=pixels
    cached=cached+1
    if cached==144 then fd:close();fd=nil end
  end
  local x=max(2-dx,min(318-w-dx,floor(fish.x+.88*nx+.5)))
  local y=max(2-dy,min(238-h-dy,floor(fish.y+.5)))
  return x+dx,y+dy,x+nx,y+ny,w,h,pixels
end
local function dot(x,y,r,ink)
  lv_canvas_draw_arc(canvas,floor(x+.5),floor(y+.5),r,0,360,ink,255,r)
end
local frames,sample,fps,clock=0,0,0,0
local previous=millis()
local started=previous
local opts={byte_order="little"}
local function feed(source) return fish:feed(clock,cfg.portion,source) end
local function draw()
  local now=millis()
  local dt=min(.1,((now-previous)&0x7fffffff)*.001)
  previous=now
  clock=clock+dt
  if color~=cfg.color then palette(cfg.color) end
  mic.set(cfg.sound)
  mic.poll(clock,feed)
  local id=fish:step(clock,dt)
  local x,y,mx,my,w,h,pixels=pose(id)
  fish:bite(clock,mx,my)
  lv_canvas_frame_begin(canvas)
  lv_canvas_fill_bg(canvas,0,255)
  lv_canvas_blit_rgb565(canvas,x,y,w,h,pixels,opts)
  for _,p in ipairs(fish.food) do
    if p.born<=clock then
      dot(p.x,p.y,3,0xcc7041)
      dot(p.x-1,p.y-1,1,0xffdb9b)
    end
  end
  local age=clock-fish.bites
  if age<.21 then
    for j=1,5 do
      local r=age*50
      dot(fish.bx+r*math.cos(j*1.257),fish.by+r*math.sin(j*1.257),1,age<.12 and 0xffdb96 or 0x925734)
    end
  end
  lv_canvas_frame_end(canvas)
  frames,sample=frames+1,sample+1
  local ms=(now-started)&0x7fffffff
  if ms>=3000 then
    fps=floor(sample*10000/ms+.5)/10
    sample,started=0,now
  end
end
local base=app.route_base()
local function json(a,status)
  return {type="application/json",status=status or "200 OK",headers={["Cache-Control"]="no-store"},body=sjson.encode(a)}
end
httpd.start({webroot=dir,auto_index=httpd.INDEX_NONE,max_handlers=24})
local function route(method,path,fn)
  local err=httpd.dynamic(method,base..path,fn)
  assert(not err,tostring(err))
end
route(httpd.GET,"/",function()
  return {type="text/html; charset=utf-8",headers={["Cache-Control"]="no-store"},body=file.getcontents(dir.."/control.html")}
end)
local function picture(name)
  route(httpd.GET,"/"..name,function()
    return {type="image/png",headers={["Cache-Control"]="no-store"},body=file.getcontents(dir.."/"..name)}
  end)
end
picture("main.png")
picture("pink.png")
route(httpd.GET,"/state",function()
  return json({version="0.2.1",frames=frames,fps=fps,cached=cached,config=cfg,color=color,
    x=floor(fish.x),y=floor(fish.y),turns=fish.turns,visits=fish.visits,pose=fish.id,
    feeds=fish.feeds,food=#fish.food,eaten=fish.eaten,last=fish.last,
    mic=mic.status,rms=floor(mic.rms),peak=floor(mic.peak),threshold=floor(mic.gate),usage=sys.usage()})
end)
route(httpd.POST,"/settings",function(req)
  local nextCfg=decode(req.getbody())
  if not nextCfg then return json({ok=false},"400 Bad Request") end
  if not file.putcontents(cfgpath,sjson.encode(nextCfg)) then return json({ok=false},"500 Internal Server Error") end
  cfg=nextCfg
  return json({ok=true,config=cfg})
end)
route(httpd.POST,"/feed",function() return json({fed=feed("web")}) end)
assert(app.set_home_exit(false))
key.on(key.HOME,function(event)
  if event==key.SHORT then feed("home")
  elseif event==key.LONG_START then timer:stop();mic.stop();if fd then fd:close() end;app.exit() end
end)
draw()
timer:alarm(33,tmr.ALARM_AUTO,draw)
