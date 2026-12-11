"""Run from package/ with lupa. Emulates the device interfaces, not timing."""
from pathlib import Path
from lupa.lua54 import LuaRuntime
import json
def native(v):
    if hasattr(v,'items'):return {native(k):native(x) for k,x in v.items()}
    return v.decode() if isinstance(v,bytes) else v
for name in (b'BettaGlow',b'Fish-Renamed_02'):
    root=b'/sd/apps/'+name
    fs={root+b'/'+p.name.encode():p.read_bytes() for p in Path('.').glob('*') if p.is_file()}
    def get(p):
        assert p.startswith(root+b'/'),p
        return fs.get(p)
    def put(p,b):
        assert p==root+b'/settings.json'
        fs[p]=b
        return True
    for boot in (1,2,3,4):
        L=LuaRuntime(encoding=None)
        g=L.globals();g.root=root;g.base=b'/'+name;g.boot=boot
        g.get=get;g.put=put
        g.encode=lambda o:json.dumps(native(o)).encode()
        def lua_value(o):
            if isinstance(o,dict): return L.table_from({k.encode():lua_value(v) for k,v in o.items()})
            return o.encode() if isinstance(o,str) else o
        g.decode=lambda b:lua_value(json.loads(b))
        L.execute(b'''
        dofile=function(p)return assert(load(get(p),p))()end
        local open,now,attempts,stops=0,0,0,0
        local tick,home,exited,stopped
        file={getcontents=get,putcontents=put,open=function(path)
          local b,p=get(path),0;open=open+1
          local reads=0
          return {read=function(_,n)
              reads=reads+1
              if boot==3 and reads==116 then n=n-10 end
              local d=b:sub(p+1,p+n);p=p+n;return d end,
            seek=function(_,s,n)assert(s=="set");p=n;return p end,close=function()open=open-1 end}
        end}
        sjson={decode=decode,encode=encode}
        app={current=function()return {entry=root.."/main.lua"}end,route_base=function()return base end,
          exit=function()exited=true end,set_home_exit=function(b)assert(not b);return true end}
        local routes={}
        httpd={start=function(o)assert(o.webroot==root,o.webroot)end,dynamic=function(_,url,fn)routes[url]=fn end,GET=1,POST=2}
        sys={usage=function()return {}end}
        millis=function()now=now+33;return now end
        tmr={create=function()return {alarm=function(_,_,_,fn)tick=fn;return true end,unregister=function()stopped=true end}end,now=function()return 5 end}
        local pad
        controller={on=function(source,fn) assert(source=="ble-main");pad=fn end}
        key={off=function(k)assert(k==5);home=nil end,HOME=5,SHORT=1,LONG_START=2,on=function(k,f)assert(k==5);home=f end}
        i2s={MODE_MASTER=1,MODE_RX=2,start=function()attempts=attempts+1;if attempts==1 then error("i2s busy")end end,
          read=function()return "" end,stop=function()stops=stops+1 end}
        for n in ("lv_scr_act lv_obj_clean lv_obj_clear_flag lv_obj_set_style_bg_color lv_obj_set_style_bg_opa lv_obj_set_pos lv_canvas_frame_begin lv_canvas_fill_bg lv_canvas_draw_arc lv_canvas_draw_rect lv_canvas_frame_end"):gmatch("%S+") do _G[n]=function()end end
        lv_canvas_create=function()return {} end
        lv_canvas_blit_rgb565=function(_,x,y,w,h,data)assert(#data==w*h*2 and x>=0 and x+w<=320 and y>=0 and y+h<=240)end
        dofile(root.."/main.lua")
        local function state()return decode(routes[base.."/state"]().body)end
        if boot==4 then
          assert(state().cached<147)
          pad("ble-main",{connected=true,pressed=32768})
          assert(exited and stopped and open==0 and not home and not pad)
          return
        end
        local function loaded()
          for i=1,150 do
            tick()
            if state().cached==147 then tick();return end
          end
          error("loading stuck")
        end
        loaded()
        assert(state().mic=="busy")
        if boot==3 then assert(state().retries==1) end
        assert(routes[base.."/"]().body==get(root.."/control.html"))
        for _,p in ipairs({"/main.png","/pink.png","/jade.png","/moon.png","/amber.png"})do assert(routes[base..p]().body==get(root..p))end
        if boot==1 then
          assert(state().color=="reef")
          local settings=routes[base.."/settings"]
          assert(settings({getbody=function()return "invalid"end}).status=="400 Bad Request")
          assert(settings({getbody=function()return '{"color":"pink","sound":1,"portion":4}'end}).status=="200 OK")
          loaded()
        else
          assert(state().config.portion==4 and state().config.sound==1 and state().color=="pink")
          for i=1,155 do tick()end
          assert(state().mic=="listening" and attempts==2)
        end
        home(key.SHORT);assert(state().feeds==1 and state().food==4)
        assert(open==0)
        file.open=function()error("SD access while swimming")end
        assert(zlib==nil)
        for i=1,360 do tick()end
        assert(state().frames>=360)
        if boot==1 then home(key.LONG_START)
        else pad("ble-main",{connected=true,pressed=boot==2 and 4096 or 32768}) end
        assert(not home and not pad)
        assert(stopped and exited and open==0 and stops==1)
        ''')
        print(name.decode(),'boot',boot,'PASS')
