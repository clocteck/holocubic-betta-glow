-- The renderer supplies a 36-frame side stroke and a separate 36-frame
-- bank for each direction. The path and the timing are chosen at runtime.
local Fish={}
Fish.__index=Fish
local min,max,sin,cos,rand=math.min,math.max,math.sin,math.cos,math.random
local function steer(v,target,maxStep)
  return v+max(-maxStep,min(maxStep,target-v))
end
function Fish.new()
  return setmetatable({x=108,y=105,vx=16,vy=0,dir=1,phase=0,go=1,
    tx=214,ty=97,speed=37,untilTime=4,turns=0,food={},eaten=0,feeds=0,
    nextFeed=0,last="none",bites=-1,visits=0},Fish)
end
function Fish:roam(t)
  local sign=self.dir
  if self.x>200 then sign=-1
  elseif self.x<120 then sign=1
  elseif rand()<.54 then sign=-sign end
  self.go=sign
  self.tx=max(89,min(231,self.x+sign*rand(38,136)))
  self.ty=rand(70,140)
  self.speed=rand(24,54)
  self.untilTime=t+rand(32,63)*.1
  self.visits=self.visits+1
end
function Fish:feed(t,amount,source)
  if #self.food>0 or t<self.nextFeed then return false end
  local side=self.x<160 and 1 or -1
  -- Land beyond the mouth, with room to approach every pellet from the same side.
  local first=rand(70,78)
  for i=1,amount do
    local offset=first+8*(i-1)
    local x=160+side*offset
    self.food[i]={x=x,home=x,y=4,born=t+(i-1)*.095,level=rand(62,85),side=side}
  end
  self.go=side
  self.feeds=self.feeds+1
  self.last=source
  self.nextFeed=t+2.5
  return true
end
function Fish:step(t,dt)
  for _,p in ipairs(self.food) do
    local age=t-p.born
    if age>=0 then
      p.y=min(125,4+min(age,1)*(p.level-4)+max(0,age-1)*3.5)
      p.x=p.home+2*sin(age*2.3+p.home)
    end
  end
  local p=self.food[1]
  if p then
    self.go=p.side
  elseif self.phase<36 and self.go==self.dir and (t>self.untilTime or
        (math.abs(self.tx-self.x)<6 and math.abs(self.ty-self.y)<10)) then
    self:roam(t)
  end
  local turning=self.phase>=36
  local rate=turning and (p and 34 or 29) or (p and 33 or 25+4*sin(t*1.3))
  -- Bound pose advance independently of position integration. Keep each
  -- seam visible for a full pose even if the next timer tick arrives late.
  self.phase=self.phase+min(1,dt*rate)
  if self.bridge then
    if self.phase>=self.bridgeEnd then
      self.phase=self.phase-1
      if self.bridge~=147 then self.phase=self.phase-36 end
      self.bridge=nil
    end
  elseif not turning and self.phase>=36 and self.go==self.dir then
    self.bridge,self.bridgeEnd=self.dir==1 and 145 or 146,37
  elseif self.phase>=72 and self.dir==-1 then
    self.bridge,self.bridgeEnd=147,73
  end
  if not self.bridge and self.phase>=72 then
    self.phase=self.phase-72
    self.dir=-self.dir
    self.turns=self.turns+1
    if not p then self.untilTime=t+math.abs(self.tx-self.x)/self.speed+1.3 end
  end
  self.id=self.bridge or ((self.dir==1 and 1 or 73)+math.floor(self.phase))
  local tx,ty,limit=self.tx,self.ty,self.speed
  if p then
    tx,ty,limit=p.x-p.side*65,max(61,p.y),96
  else ty=ty+4*sin(t*1.85) end
  local bank=self.bridge and (self.bridge==147 and 1 or 0) or max(0,(self.phase-36)/36)
  local vx=max(-limit,min(limit,(tx-self.x)*(p and 4.2 or 1.8)))
  if bank>0 then
    vx=cos(bank*math.pi)*self.dir*24
    ty=self.y-7*sin(bank*math.pi)
  elseif self.dir~=self.go then vx=self.dir*5 end
  local vy=max(-limit,min(limit,(ty-self.y)*(p and 4.3 or 1.65)))
  self.vx=steer(self.vx,vx,dt*(p and 285 or 95))
  self.vy=steer(self.vy,vy,dt*(p and 270 or 78))
  self.x=max(84,min(236,self.x+self.vx*dt))
  self.y=max(55,min(149,self.y+self.vy*dt))
  return self.id
end
function Fish:bite(t,mx,my)
  local p=self.food[1]
  if not p or self.phase>=36 or self.dir~=p.side or t-self.bites<.23 then return end
  if (p.x-mx)^2+(p.y-my)^2<=49 then
    table.remove(self.food,1)
    self.bites,self.bx,self.by=t,mx,my
    self.eaten=self.eaten+1
    if #self.food==0 then
      self.nextFeed=max(t+1.4,self.nextFeed)
      self.tx,self.ty,self.untilTime=self.x,rand(90,125),t+.7
    end
  end
end
return Fish
