-- 8 kHz mono, 16 ms analysis windows. Same three RMS sensitivity levels as Cyber Aquarium.
local threshold={1100,440,160}
local m={level=0,status="off",rms=0,peak=0,gate=0}
function m.stop()
  if m.status=="listening" then pcall(i2s.stop,0) end
  m.status,m.rms,m.peak,m.gate="off",0,0,0
end
function m.set(level)
  if level==m.level then return end
  m.stop()
  m.level,m.retry=level,0
end
function m.sample(rms,t,trigger)
  m.rms=rms
  m.peak=math.max(m.peak*.958,rms)
  if t<m.ready then
    m.noise=m.noise*.8+rms*.2
    return
  end
  m.gate=math.max(threshold[m.level],m.noise*3.2+45)
  if rms<m.gate*.55 then
    m.armed=true
    m.noise=m.noise*.97+rms*.03
  elseif m.armed and rms>=m.gate then
    m.armed=false
    trigger("sound")
  end
end
function m.poll(t,trigger)
  if m.level==0 then return end
  if m.status~="listening" then
    if t<m.retry then return end
    m.retry=t+5
    if not i2s then m.status="unavailable";return end
    local ok=pcall(i2s.start,0,{mode=i2s.MODE_MASTER|i2s.MODE_RX,rate=8000,bits=32,
      channel=i2s.CHANNEL_ONLY_LEFT,format=i2s.FORMAT_I2S,buffer_count=4,buffer_len=128})
    if not ok then m.status="busy";return end
    m.status,m.ready,m.noise,m.armed,m.rest="listening",t+.45,0,false,""
  end
  local ok,data=pcall(i2s.read,0,2048,0)
  if not ok then m.stop();m.status="busy";m.retry=t+5;return end
  if not data or #data==0 then return end
  data=m.rest..data
  local pos=1
  while pos+511<=#data do
    local sum,sq=0,0.0
    for j=pos+2,pos+510,4 do
      local lo,hi=data:byte(j,j+1)
      local v=lo+256*(hi>=128 and hi-256 or hi)
      sum=sum+v
      sq=sq+v*v
    end
    m.sample(math.sqrt(math.max(0,sq/128-(sum/128)^2)),t,trigger)
    pos=pos+512
  end
  m.rest=data:sub(pos)
end
return m
