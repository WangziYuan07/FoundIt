// Run with node tests/report.test.cjs
const assert = require('node:assert/strict');
let click, calls = 0;
const button = {
  dataset: {url: '/api/items/17/report'},
  addEventListener(event, handler) { click = handler; }
};
const feedback = {};
global.document = {getElementById: id => id === 'reportBtn' ? button : feedback};
require('../static/js/item-report.js');

(async () => {
  global.fetch = async () => { calls++; throw new Error('offline'); };
  await Promise.all([click(), click()]);
  assert.equal(calls, 1);
  assert.equal(button.disabled, false);
  assert.match(feedback.textContent, /try again/);
  for (const result of [{ok:false}, {ok:true,json:()=>({ok:false})}]) {
    global.fetch = async () => result;
    await click();
    assert.equal(button.textContent, 'Retry report');
    assert.equal(button.disabled, false);
  }
  global.fetch = async (url, options) => {
    assert.equal(url, '/api/items/17/report');
    assert.equal(options.method, 'POST');
    return {ok:true, json:()=>({ok:true})};
  };
  await click();
  assert.equal(button.disabled, true);
  assert.equal(button.textContent, 'Reported');
  console.log('Report interaction checks passed');
})();
