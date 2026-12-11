from pathlib import Path
import struct,sys
from lupa.lua54 import LuaRuntime
L=LuaRuntime()
L.globals().fish=L.execute(Path("swim.lua").read_text(encoding="utf8"))
L.globals().mic=L.execute(Path('rms.lua').read_text(encoding='utf8'))
for style in ('reef','pink','jade','amber','moon'):
 data=Path(style+'.pack').read_bytes()
 data=data[:168*16]
 L.globals().poses=L.table_from([L.table_from(row) for row in struct.iter_unpack('<IIhhBBbb',data)])
 L.execute("""
math.randomseed(6899)
for _,case in ipairs({{1,35,1,2},{-1,35,85,86},{-1,83,1,2},{1,83,85,86}}) do
  local f=fish.new()
  f.dir,f.go,f.phase=case[1],case[1],case[2]+.95
  assert(f:step(0,.06)==case[3])
  assert(f:step(0,.06)==case[4])
end
local f=fish.new()
local t=0
local slow=0
local peak=0
local steps=0
for i=1,250 do
  local amount=i%8+1
  local start=t+math.random(2,8)
  local done=false
  local x0,y0
  while true do
    local dt=math.random(28,50)/1000
    t=t+dt
    if not done and t>=start then assert(f:feed(t,amount,"web"));done=true end
    local id=f:step(t,dt)
    local _,_,dx,dy,w,h,nx,ny=table.unpack(poses[id])
    local x=math.max(2-dx,math.min(318-w-dx,math.floor(f.x+.88*nx+.5)))
    local y=math.max(2-dy,math.min(238-h-dy,math.floor(f.y+.5)))
    if x0 then peak=math.max(peak,math.abs(x+nx-x0)) end
    x0=x+nx
    f:bite(t,x+nx,y+ny)
    if done and #f.food==0 then slow=math.max(slow,t-start);break end
    if t-start>=12 then error(table.concat({i,t,f.x,f.y,f.dir,f.food[1].x,f.food[1].y},',')) end
  end
end
print('meals',f.feeds,'bites',f.eaten,'turns',f.turns,'slowest',slow,'max head step',peak)
for level=1,3 do
 local hits=0
 local function hit()hits=hits+1 end
 mic.set(level);mic.armed=false;mic.noise=0;mic.ready=.45
 for _,a in ipairs({20,220,220,20,600,20,1300}) do mic.sample(a,1,hit) end
 assert(hits==level)
end
""")
