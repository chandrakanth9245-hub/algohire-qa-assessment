#!/bin/bash
export CHROME_PATH=${CHROME_PATH:?set CHROME_PATH to a Chrome/Chromium binary}
cd "$(dirname "$0")"; mkdir -p lh  # needs lighthouse available to npx: npm i lighthouse
D=$(date +%Y-%m-%d)
for spec in "home|https://automationintesting.online/" "reservation|https://automationintesting.online/reservation/1?checkin=2031-05-10&checkout=2031-05-12"; do
  name=${spec%%|*}; u=${spec#*|}
  for form in desktop mobile; do
    if [ $form = desktop ]; then PRESET="--preset=desktop"; else PRESET=""; fi
    npx lighthouse "$u" $PRESET --only-categories=performance,accessibility --output=json --output-path=lh/${name}_${form}.json --chrome-flags="--headless=new --no-sandbox" --quiet > lh/${name}_${form}.log 2>&1
    echo "$name $form exit $?" >> lh/status.txt
  done
done
echo ALLDONE >> lh/status.txt
