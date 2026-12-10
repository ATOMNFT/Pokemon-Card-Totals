// Dependency-free interaction checks with a controlled clock and browser surface.
const {readFileSync}=require('node:fs');
const vm=require('node:vm');
const assert=require('node:assert/strict');
const html=readFileSync(require('node:path').join(__dirname,'../static/index.html'),'utf8');
const script=html.match(/<script>([\s\S]*?)<\/script>/)[1];
async function boot(preferences={}){
 const elements={};
 for(const [,id] of html.matchAll(/id="([^"]+)"/g))elements[id]={value:'',checked:false,hidden:id==='settings',textContent:'',classList:{toggle(){}},addEventListener(event,fn){this[event]=fn},setAttribute(key,value){this[key]=value},focus(){}};
 elements.theme.value='pikachu';elements.theme.options=['pikachu','gengar','charizard','blastoise','pokeball'].map(value=>({value}));
 elements['glass-opacity'].value='60';elements['glass-blur'].value='22';elements['auto-refresh'].value='0';
 let clock=1000,nextId=0,calls=0,fail=false,stored=JSON.stringify(preferences);const timers=new Map(),listeners={},style={},classes=new Set();
 const document={hidden:false,body:{dataset:{},style:{setProperty:(k,v)=>style[k]=v},classList:{add:k=>classes.add(k),toggle:(k,on)=>on?classes.add(k):classes.delete(k)}},getElementById:id=>elements[id],addEventListener:(e,f)=>listeners[e]=f};
 class ClockDate extends Date{static now(){return clock}}
 const context={document,window:{addEventListener(){}},Date:ClockDate,URLSearchParams,location:{search:'?widget=1'},localStorage:{getItem:()=>stored,setItem:(k,v)=>stored=v},setTimeout:(fn,delay)=>{timers.set(++nextId,{fn,delay});return nextId},clearTimeout:id=>timers.delete(id),fetch:async url=>{if(url==='/api/refresh'){calls++;if(fail)throw Error('offline')}return {ok:true,json:async()=>({languages:{en:{total:123,delta:5,latest_set:{code:'DLR',name:'Delta Reign',release_date:'2026-11-06',code_source:'official'}},ja:{total:45,delta:0}}})}}};
 vm.createContext(context);vm.runInContext(script,context);await new Promise(setImmediate);
 return {elements,document,style,classes,timers,listeners,context,get calls(){return calls},get saved(){return JSON.parse(stored)},advance:ms=>clock+=ms,setFail:value=>fail=value};
}
(async()=>{
 let b=await boot({theme:'gengar',compact:true});assert.equal(b.document.body.dataset.theme,'gengar');assert(b.classes.has('compact'));assert.equal(b.timers.size,0);assert.equal(b.elements['en-total'].textContent,'123');assert.equal(b.elements['en-set-code'].textContent,'DLR');assert.equal(b.elements['en-set'].hidden,false);b.elements['show-newest-set'].checked=false;b.elements['show-newest-set'].change();assert.equal(b.saved.showNewestSet,false);assert(b.classes.has('hide-newest-set'));const restored=await boot(b.saved);assert(restored.classes.has('hide-newest-set'));
 b.elements['glass-opacity'].value='85';b.elements['glass-opacity'].input();assert.equal(b.style['--glass-opacity'],.85);assert.equal(b.saved.opacity,85);
 b.elements['glass-blur'].value='0';b.elements['glass-blur'].input();assert.equal(b.style['--glass-blur'],'0px');assert.equal(b.saved.blur,0);
 b.elements['auto-refresh'].value='3600000';b.elements['auto-refresh'].change();assert.equal([...b.timers.values()][0].delay,3600000);
 b.document.hidden=true;b.listeners.visibilitychange();assert.equal(b.timers.size,0);b.advance(3600001);b.document.hidden=false;b.listeners.visibilitychange();assert.equal([...b.timers.values()][0].delay,0);
 const [timerId,timer]=[...b.timers.entries()][0];b.timers.delete(timerId);await timer.fn();await new Promise(setImmediate);assert.equal(b.calls,1);assert.equal(b.timers.size,1);assert.equal([...b.timers.values()][0].delay,3600000);
 await Promise.all([b.context.refresh(),b.context.refresh()]);assert.equal(b.calls,2);
 b.setFail(true);await b.context.refresh();assert.match(b.elements.status.textContent,/failed/);assert.equal(b.timers.size,1);
 b.elements['auto-refresh'].value='0';b.elements['auto-refresh'].change();assert.equal(b.timers.size,0);
 b=await boot({opacity:999,blur:-20,interval:123,theme:'invalid'});assert.equal(Number(b.elements['glass-opacity'].value),100);assert.equal(Number(b.elements['glass-blur'].value),0);assert.equal(b.elements['auto-refresh'].value,'0');assert.equal(b.document.body.dataset.theme,'pikachu');
 b=await boot({opacity:35,blur:9,interval:86400000,theme:'pokeball'});assert.equal(b.style['--glass-opacity'],.35);assert.equal(b.style['--glass-blur'],'9px');assert.equal([...b.timers.values()][0].delay,86400000);
 b.elements['settings-tab'].click();assert.equal(b.elements.settings.hidden,false);assert.equal(b.elements['totals-panel'].hidden,true);
 console.log('Settings, persistence, bounds, hidden-page scheduling, manual mode, failed retry, and overlap checks passed.');
})().catch(error=>{console.error(error);process.exitCode=1});
