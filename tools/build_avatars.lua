-- Builds 30 R6 avatars in workspace.Avatars30 from pools stored in ServerStorage.CatalogPools (JSON)
-- pools = {tshirt={...}, shirt={...}, pants={...}, hair={...}}
local HS = game:GetService("HttpService"); local Players = game:GetService("Players")
local pools = HS:JSONDecode(game:GetService("ServerStorage").CatalogPools.Value)
local FACE = "rbxassetid://130492232892192"
local rng = Random.new(2026)
local skins = {Color3.fromRGB(234,184,146), Color3.fromRGB(245,210,180), Color3.fromRGB(204,142,105), Color3.fromRGB(160,105,75), Color3.fromRGB(124,80,58), Color3.fromRGB(255,204,153)}
local torsoCols = {Color3.fromRGB(250,250,250), Color3.fromRGB(35,35,40), Color3.fromRGB(225,70,70), Color3.fromRGB(70,130,230), Color3.fromRGB(250,215,80), Color3.fromRGB(120,200,120), Color3.fromRGB(255,140,190)}
local function shuffle(t) local c = table.clone(t); for i = #c, 2, -1 do local j = rng:NextInteger(1, i); c[i], c[j] = c[j], c[i] end; return c end
local hair, tees, shirts, pants = shuffle(pools.hair), shuffle(pools.tshirt), shuffle(pools.shirt), shuffle(pools.pants)
local function solve(m, rootCF)
  local root = m:FindFirstChild("HumanoidRootPart"); root.CFrame = rootCF
  local placed = {[root] = true}; local joints = {}
  for _, j in ipairs(m:GetDescendants()) do if (j:IsA("Motor6D") or j:IsA("Weld")) and j.Part0 and j.Part1 then table.insert(joints, j) end end
  local progress = true
  while progress do progress = false
    for _, j in ipairs(joints) do
      if placed[j.Part0] and not placed[j.Part1] then j.Part1.CFrame = j.Part0.CFrame * j.C0 * j.C1:Inverse(); placed[j.Part1] = true; progress = true
      elseif placed[j.Part1] and not placed[j.Part0] then j.Part0.CFrame = j.Part1.CFrame * j.C1 * j.C0:Inverse(); placed[j.Part0] = true; progress = true end
    end
  end
  for _, p in ipairs(m:GetDescendants()) do if p:IsA("BasePart") then p.Anchored = true end end
end
local old = workspace:FindFirstChild("Avatars30"); if old then old:Destroy() end
local folder = Instance.new("Folder"); folder.Name = "Avatars30"; folder.Parent = workspace
local hi, ti, si, pi = 0, 0, 0, 0
local function nextOf(t, i) i = i % #t + 1; return t[i], i end
local log = {}
for n = 1, 30 do
  local m
  for attempt = 1, 4 do
    local d = Instance.new("HumanoidDescription")
    local h; h, hi = nextOf(hair, hi); d.HairAccessory = tostring(h)
    local useTee = (#tees > 0) and (n % 3 ~= 0)
    local sk = skins[rng:NextInteger(1, #skins)]
    d.HeadColor = sk; d.LeftArmColor = sk; d.RightArmColor = sk; d.LeftLegColor = sk; d.RightLegColor = sk; d.TorsoColor = sk
    if useTee then local t; t, ti = nextOf(tees, ti); d.GraphicTShirt = t; local tc = torsoCols[rng:NextInteger(1, #torsoCols)]; d.TorsoColor = tc
      if rng:NextNumber() < 0.5 then d.LeftArmColor = tc; d.RightArmColor = tc end
    elseif #shirts > 0 then local s; s, si = nextOf(shirts, si); d.Shirt = s end
    if #pants > 0 then local p; p, pi = nextOf(pants, pi); d.Pants = p end
    local ok, res = pcall(function() return Players:CreateHumanoidModelFromDescription(d, Enum.HumanoidRigType.R6) end)
    if ok and res:FindFirstChildOfClass("Accessory") and (not d.Pants or d.Pants == 0 or res:FindFirstChildOfClass("Pants")) then m = res; break end
    if ok then res:Destroy() end
    task.wait(0.2)
  end
  if m then
    m.Name = string.format("Avatar%02d", n)
    for _, x in ipairs(m:GetDescendants()) do if x:IsA("LuaSourceContainer") then x:Destroy() end end
    m:FindFirstChildOfClass("Humanoid").DisplayDistanceType = Enum.HumanoidDisplayDistanceType.None
    for _, dd in ipairs(m.Head:GetChildren()) do if dd:IsA("Decal") then dd:Destroy() end end
    local f = Instance.new("Decal"); f.Name = "face"; f.Face = Enum.NormalId.Front; f.Texture = FACE; f.Parent = m.Head
    m.Parent = folder
    solve(m, CFrame.new(((n - 1) % 6) * 7, 3, math.floor((n - 1) / 6) * 9) * CFrame.Angles(0, math.pi, 0))
  else table.insert(log, "fail " .. n) end
  if n % 5 == 0 then task.wait() end
end
return "built " .. #folder:GetChildren() .. " " .. table.concat(log, ",")
