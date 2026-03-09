local http = require "resty.http"
local cjson = require "cjson.safe"

local function fetch_json(url, headers)
  local httpc = http.new()
  httpc:set_timeout(5000)

  local res, err = httpc:request_uri(url, {
    method = "GET",
    headers = headers
  })

  if not res then
    return nil, "request failed: " .. (err or "unknown")
  end

  if res.status >= 300 then
    return nil, "upstream status " .. tostring(res.status) .. " from " .. url
  end

  local body, decode_err = cjson.decode(res.body)
  if not body then
    return nil, "json decode failed: " .. (decode_err or "unknown")
  end

  return body, nil
end

local headers = {
  ["Accept"] = "application/json",
  ["X-Dashboard-Mode"] = "kong-only",
  ["X-Frontend-Channel"] = "medewerkerportaal"
}

local profile, err_profile = fetch_json("http://profile:5000/data?view=dashboard", headers)
local grades, err_grades = fetch_json("http://grades:5000/data?view=dashboard", headers)
local schedule, err_schedule = fetch_json("http://schedule:5000/data?view=dashboard", headers)
local alerts, err_alerts = fetch_json("http://alerts:5000/data?view=dashboard", headers)

if err_profile or err_grades or err_schedule or err_alerts then
  return kong.response.exit(502, {
    message = "Failed to assemble student dashboard in Kong",
    assembledBy = "kong-gateway-bff",
    errors = {
      profile = err_profile,
      grades = err_grades,
      schedule = err_schedule,
      alerts = err_alerts
    }
  }, {
    ["Content-Type"] = "application/json",
    ["X-Kong-Scenario"] = "demo2-kong-only"
  })
end

local today = schedule and schedule.today or {}
local next_class = nil
if today and #today > 0 then
  next_class = today[1]
end

local dashboard = {
  assembledBy = "kong-gateway-bff",
  sources = { "profile", "grades", "schedule", "alerts" },
  profile = profile,
  grades = grades,
  schedule = schedule,
  alerts = alerts,
  summary = {
    student = profile and profile.name or nil,
    program = profile and profile.program or nil,
    gradeCount = grades and grades.grades and #grades.grades or 0,
    alertCount = alerts and alerts.alerts and #alerts.alerts or 0,
    nextClass = next_class
  }
}

return kong.response.exit(200, dashboard, {
  ["Content-Type"] = "application/json",
  ["X-Kong-Scenario"] = "demo2-kong-only"
})