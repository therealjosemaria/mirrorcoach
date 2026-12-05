const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const source = fs.readFileSync('apps/pt-plus-live/coaching-log.js', 'utf8');

function harness() {
  const listeners = new Map();
  class Element {
    constructor() { this.children = []; this.textContent = ''; }
    append(...nodes) { for (const n of nodes) { n.parent = this; this.children.push(n); } }
    prepend(node) { node.parent = this; this.children.unshift(node); }
    remove() { this.parent.children.splice(this.parent.children.indexOf(this), 1); }
    replaceChildren() { this.children = []; }
  }
  const list = new Element();
  const window = {addEventListener(type, fn) { listeners.set(type, fn); }};
  const document = {getElementById: id => id === 'coaching-log' ? list : null,
    createElement: () => new Element()};
  vm.runInNewContext(source, {window, document, Number, Object, Map, Set});
  const observe = (evidence, elapsed = 24, events = [], id = 'workout-a', checks = []) =>
    window.ptCoachingLog.observe({workout: {stage:'active', workout_id:id, elapsed, current_reps:3, checks},
      correction_evidence:evidence, events});
  return {window, list, observe, listeners};
}

test('warranted detection appears before speech, with no invented rep and no per-frame duplicates', () => {
  const {window, list, observe} = harness();
  assert.equal(list.children.length, 0);
  observe({stance:'warranted'});
  observe({stance:'warranted'});
  observe({stance:'unknown'});
  observe({stance:'warranted'});
  assert.equal(list.children.length, 1);
  assert.equal(list.children[0].children[0].textContent, '00:24 · Rep unknown · Stance narrower than reference');
  assert.equal(list.children[0].children[1].textContent, 'Not spoken');
  const id = window.ptCoachingLog.latest('stance');
  window.ptCoachingLog.playback(id, 'playing');
  assert.equal(list.children[0].children[1].textContent, 'Playing');
  window.ptCoachingLog.playback(id, 'spoken');
  assert.equal(list.children[0].children[1].textContent, 'Spoken');
});

test('cleared starts a new detection episode; delayed audio updates the original episode', () => {
  const {window, list, observe} = harness();
  observe({hips:'warranted'}, 5); const old = window.ptCoachingLog.latest('hips');
  observe({hips:'cleared'}, 6);
  observe({hips:'warranted'}, 7); const next = window.ptCoachingLog.latest('hips');
  assert.notEqual(old, next); assert.equal(list.children.length, 2);
  window.ptCoachingLog.playback(old, 'spoken');
  assert.equal(list.children[0].children[1].textContent, 'Not spoken');
  assert.equal(list.children[1].children[1].textContent, 'Spoken');
  window.ptCoachingLog.playback(next, 'interrupted');
  assert.equal(list.children[0].children[1].textContent, 'Playback interrupted');
});

test('explicit affirmation events only, distinct workout clears prior data and log is bounded', () => {
  const {list, observe, listeners} = harness();
  observe({stance:'cleared'}); assert.equal(list.children.length, 0);
  observe({}, 3, [{kind:'affirmation', id:1, text:'Good stance.'}]);
  observe({}, 3, [{kind:'affirmation', id:1, text:'Good stance.'}]);
  assert.equal(list.children.length, 1);
  assert.match(list.children[0].children[0].textContent, /Good stance\.$/);
  for (let id=2; id<=511; id++) observe({}, id, [{kind:'affirmation', id, text:`Approved ${id}`}]);
  assert.equal(list.children.length, 500);
  observe({torso:'warranted'}, 0, [], 'workout-b');
  assert.equal(list.children.length, 1);
  listeners.get('pt-session-expired')();
  assert.equal(list.children.length, 0);
});


test('framing and position transitions each create separate rows without claiming unseen conditions', () => {
  const {list, observe} = harness();
  const state = (label, value, reason = '') => ({label, state:value, reason});
  const checks = [state('Fresh video','unknown'),state('Person in view','unknown'),
    state('Centered in frame','unknown'),state('Squat tracking landmarks','unknown')];
  observe({},0,[],'workout-a',checks);
  assert.equal(list.children.length,0,'initial unknown does not invent detections');
  checks[0]=state('Fresh video','green'); checks[1]=state('Person in view','green');
  checks[2]=state('Centered in frame','green'); checks[3]=state('Squat tracking landmarks','green');
  observe({stance:'warranted'},1,[],'workout-a',checks);
  observe({stance:'warranted'},2,[],'workout-a',checks);
  assert.equal(list.children.length,5,'each check and the stance issue has its own row');
  const text = () => list.children.map(row => row.children[0].textContent);
  assert.ok(text().some(t => t.includes('Person in view')));
  assert.ok(text().some(t => t.includes('Position check passed')));
  assert.ok(text().some(t => t.includes('Stance narrower than reference')));
  checks[1]=state('Person in view','red','A foot is not visible');
  checks[2]=state('Centered in frame','red');
  observe({},3,[],'workout-a',checks);
  observe({},4,[],'workout-a',checks);
  assert.equal(list.children.length,7,'repeated frames do not create repeated rows');
  assert.ok(text().some(t => t.includes('Person view needs attention')));
  assert.ok(text().some(t => t.includes('Position check needs attention')));
  assert.ok(!text().some(t => /person is out of frame/i.test(t)),'partial crop is not asserted to be absence');
  checks[1]=state('Person in view','unknown');
  observe({},5,[],'workout-a',checks);
  assert.ok(text().some(t => t.includes('Person view unverified')));
  checks[1]=state('Person in view','green');
  observe({},6,[],'workout-a',checks);
  assert.equal(text().filter(t => t.includes('Person in view')).length,2,'recovery appears as a new observed transition');
  assert.equal(list.children[0].children[1].textContent,'Observed');
});

test('stance, hips, and torso each receive a separate not-spoken row', () => {
  const {list, observe} = harness();
  observe({stance:'warranted',hips:'warranted',torso:'warranted'});
  assert.equal(list.children.length,3);
  assert.ok(list.children.some(row => row.children[0].textContent.includes('Stance')));
  assert.ok(list.children.some(row => row.children[0].textContent.includes('Hip movement')));
  assert.ok(list.children.some(row => row.children[0].textContent.includes('Torso inclination')));
  assert.ok(list.children.every(row => row.children[1].textContent === 'Not spoken'));
});


test('active workout status reports feed loss and recovery without waiting for another frame', () => {
  const {list, observe, listeners} = harness();
  const event = (state, elapsed) => listeners.get('pt-workout-view')({detail:{
    stage:'active',workout_id:'workout-a',elapsed,
    checks:[{label:'Fresh video',state}],
  }});
  event('green',1); event('green',2); event('red',3); event('red',4);
  observe({},4,[],'workout-a',[{label:'Fresh video',state:'red'}]);
  event('green',5);
  const text = list.children.map(row => row.children[0].textContent);
  assert.equal(text.length,3);
  assert.equal(text.filter(t => t.includes('Camera frames available')).length,2);
  assert.equal(text.filter(t => t.includes('Fresh camera frames unavailable')).length,1);
  listeners.get('pt-workout-view')({detail:{stage:'stopped',workout_id:'workout-a',elapsed:6,
    checks:[{label:'Fresh video',state:'red'}]}});
  assert.equal(list.children.length,3,'a stopped workout is not described as a lost feed');
});
