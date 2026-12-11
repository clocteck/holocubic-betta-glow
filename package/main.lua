-- BettaGlow 0.3.2. Deskworlds poses, live movement and feeding.
local dir=assert(app.current().entry:match("^(.*)/[^/]+$"))
math.randomseed(tmr.now()&0x7fffffff)
local fish=dofile(dir.."/swim.lua").new()
local mic=dofile(dir.."/rms.lua")
local floor,min,max=math.floor,math.min,math.max
local colors={reef=true,pink=true,jade=true,amber=true,moon=true}
local function valid(c)
  return type(c)=="table" and colors[c.color]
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
local loadingAt,loadMs,late,worst=0,0,0,0
local sd,split,gc=0,0,0
local function palette(name)
  sd,split,gc=0,0,0
  mic.stop()
  mic.level=0
  if fd then fd:close();fd=nil end
  loadingAt=millis()
  cache,cached,offset={},0,168*16
  if collectgarbage then collectgarbage("collect") end
  fd=assert(file.open(dir.."/"..name..".pack","r"))
  index=assert(fd:read(offset))
  assert(#index==offset and string.unpack("<I4",index)==offset,"wrong animation format")
  color=name
end
-- Decode in file order, yielding to keys and HTTP between short batches.
-- The animation loop never opens the SD card or inflates a frame.
local function warm()
  local start=millis()
  repeat
    local id=cached+1
    local at,n,dx,dy,w,h,nx,ny=string.unpack("<I4I4i2i2I1I1i1i1",index,1+(id-1)*16)
    assert(offset==at)
    local t=millis()
    local buf=assert(fd:read(n))
    sd=sd+millis()-t
    t=millis()
    assert(#buf==n,"short animation read")
    local strips,pos={},1
    for top=0,h-1,18 do
      local left,width=buf:byte(pos,pos+1)
      local rows=min(18,h-top)
      local size=width*rows*2
      assert(left+width<=w and pos+1+size<=n,"invalid strip")
      if width>0 then
        strips[#strips+1]={left,top,width,rows,buf:sub(pos+2,pos+1+size)}
      end
      pos=pos+2+size
    end
    assert(pos==n+1)
    split=split+millis()-t
    offset=at+n
    cache[id]={dx,dy,w,h,nx,ny,strips}
    cached=id
    if id%8==0 then t=millis();collectgarbage("collect");gc=gc+millis()-t end
  until cached==168 or ((millis()-start)&0x7fffffff)>=45
  if cached==168 then
    fd:close()
    fd,index=nil,nil
    loadMs=(millis()-loadingAt)&0x7fffffff
  end
end
local function pose(id)
  local dx,dy,w,h,nx,ny,pixels=table.unpack(cache[id])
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
local function blit(x,y,strips)
  for i=1,#strips do
    local r=strips[i]
    lv_canvas_blit_rgb565(canvas,x+r[1],y+r[2],r[3],r[4],r[5],opts)
  end
end
local function feed(source) return fish:feed(clock,cfg.portion,source) end
local closed=false
local problem,retries="",0
local function draw()
  if closed then return end
  if color~=cfg.color then
    retries,problem=0,""
    palette(cfg.color)
    sample,fps,late,worst=0,0,0,0
  end
  if fd then
    warm()
    local first=cache[1]
    lv_canvas_frame_begin(canvas)
    lv_canvas_fill_bg(canvas,0,255)
    blit(160+first[1],116+first[2],first[7])
    lv_canvas_draw_rect(canvas,88,213,144,3,0x253042,255)
    lv_canvas_draw_rect(canvas,88,213,max(1,floor(cached*144/168)),3,0x87e5ed,255)
    lv_canvas_frame_end(canvas)
    previous=millis()
    started=previous
    return
  end
  if frames%90==0 then collectgarbage("collect") end
  local now=millis()
  local elapsed=(now-previous)&0x7fffffff
  if elapsed<16 then return end
  if elapsed>55 then late=late+1 end
  worst=max(worst,elapsed)
  local dt=min(.066,elapsed*.001)
  previous=now
  clock=clock+dt
  mic.set(cfg.sound)
  mic.poll(clock,feed)
  local id=fish:step(clock,dt)
  local x,y,mx,my,w,h,pixels=pose(id)
  fish:bite(clock,mx,my)
  lv_canvas_frame_begin(canvas)
  lv_canvas_fill_bg(canvas,0,255)
  blit(x,y,pixels)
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
for name in pairs(colors) do if name~="reef" then picture(name..".png") end end
route(httpd.GET,"/state",function()
  return json({version="0.3.2",sd_ms=sd,split_ms=split,gc_ms=gc,problem=problem,retries=retries,frames=frames,fps=fps,cached=cached,load_ms=loadMs,late=late,max_ms=worst,config=cfg,color=color,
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
local pad="ble-main"
local function leave()
  if closed then return end
  closed=true
  timer:unregister()
  if controller and controller.on then pcall(controller.on,pad,nil) end
  key.off(key.HOME)
  mic.stop()
  if fd then fd:close();fd=nil end
  app.exit()
end
key.on(key.HOME,function(event)
  if event==key.SHORT then feed("home")
  elseif event==key.LONG_START then leave() end
end)
if controller and controller.on then
  controller.on(pad,function(_,ev)
    if ev.connected~=false and ((ev.pressed or 0)&(4096|32768))~=0 then leave() end
  end)
end
local function update()
  if problem~="" and cfg.color==color then return end
  local ok,err=pcall(draw)
  if ok then return end
  if fd and retries<2 then
    retries=retries+1
    collectgarbage("collect")
    local moved,pos=pcall(fd.seek,fd,"set",offset)
    if moved and pos==offset then return end
  end
  problem=tostring(err)
  print("Betta Glow: "..problem)
end
update()
assert(timer:alarm(33,tmr.ALARM_AUTO,update))
