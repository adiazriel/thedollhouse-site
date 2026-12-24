#!/bin/bash
# compact summary of out/all.log
cd "$(dirname "$0")"; grep -E "^(chromium|webkit|chromium-iphone|webkit-iphone|bar|nick|country|fixes|tap) |FAIL|^    [{\[]|py\", line [0-9]+, in <module>" ${1:-out/all.log} | grep -v "tap .* errors \[\]" | cut -c1-${2:-200}
