// Run from the repo root, without a browser or a device.
const vm = require('node:vm');
const fs = require('node:fs');
const assert = require('node:assert/strict');
function element() {
  return { children: [], dataset: {}, style: {}, setAttribute() {},
    append(...nodes) { this.children.push(...nodes); this.lastChild = nodes.at(-1); } };
}
for (const file of ['info','control']) {
  const script = fs.readFileSync('package/'+file+'.html','utf8').match(/<script>([\s\S]*?)<\/script>/)[1];
  for (const [lang,title] of Object.entries({'zh-CN':'幻彩斗鱼','zh-Hant':'幻彩鬥魚',en:'Betta Glow',ja:'彩りベタ',fr:'Betta Glow'})) {
    const nodes = {levels:element()};
    nodes.levels.append(...Array.from({length:4},element));
    const document = {documentElement:element(), getElementById:id=>nodes[id]??=element(), createElement:element, hidden:true};
    const env = {document,URLSearchParams,location:{search:'?lang='+lang},setTimeout(){}};
    env.window = env;
    vm.runInNewContext(script,env);
    assert.equal(document.title,title);
    assert.match(nodes.keys.textContent,/SELECT/);
    if (file==='control') {
      assert.equal(nodes.tones.children.length,5);
      vm.runInNewContext("if(t.length!==30)throw Error('translation'); cfg={color:'jade',portion:3,sound:2};render();show({color:'jade',cached:84,mic:'off',food:0,peak:0,rms:0})",env);
      assert.match(nodes.rate.textContent,/50%/);
      assert.equal(nodes.feed.disabled,true);
    }
    console.log(file,lang,'OK');
  }
}
