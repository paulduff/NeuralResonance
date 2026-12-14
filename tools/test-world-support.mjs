// Exercise the real polling and rendering path with a local DOM fixture.
// No network, WebGL, live WorldSim or DNNE required.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { Vector3 } from '../src/NRE.BlazorEditor/wwwroot/vendor/three/three.module.min.js';
import { pollWorldState } from '../src/NRE.BlazorEditor/wwwroot/js/world-editor.js';

const page = readFileSync(new URL('../src/NRE.BlazorEditor/Components/Pages/Editor.razor', import.meta.url), 'utf8');
function element() {
    const classes = new Set();
    return {
        style: {}, textContent: '', hidden: false, replaceChildren() {},
        classList: {
            toggle(key, on) { if (on) classes.add(key); else classes.delete(key); },
            remove(key) { classes.delete(key); }, contains(key) { return classes.has(key); }
        }
    };
}
const nodes = new Map(Array.from(page.matchAll(/\bid="([^"]+)"/g), m => [m[1], element()]));
const buttons = new Map(['resume','pause','reset'].map(name => ['[data-world-command="' + name + '"]', element()]));
buttons.set('.world-compass > i', element());
globalThis.document = { getElementById: id => nodes.get(id), querySelector: k => buttons.get(k) };
const state = {
    pollSequence: 0, disposed: false, seed: 317, hasFramedAvatar: true,
    motorDrive: {}, motion: {}, articulation: { balance: {} }, targetPosition: new Vector3(),
    trail: { points: [new Vector3()] }
};
const text = id => nodes.get(id).textContent;
const load = side => text(side + 'FootLoadChannelValue');
const heel = side => text(side + 'FootLongitudinalChannelValue');
const bar = nodes.get('leftFootLongitudinalChannel');
function fixture() {
    return {
        available: true, status: 'live', ageSeconds: 0,
        support: { tick: 19, source: 'worldsim-ankle-estimate', leftRegionsValid: true, rightRegionsValid: true },
        state: {
            worldReady: true, running: true, worldTick: 19, bodySampleTick: 19, avatarGrounded: true,
            articulation: {
                leftFootLoadNewtons: 100, rightFootLoadNewtons: 0,
                leftFootPressure: { heelMedialLoadNewtons: 45, heelLateralLoadNewtons: 35, forefootMedialLoadNewtons: 15, forefootLateralLoadNewtons: 5 },
                rightFootPressure: { heelMedialLoadNewtons: 0, heelLateralLoadNewtons: 0, forefootMedialLoadNewtons: 0, forefootLateralLoadNewtons: 0 },
                musculoskeletal: { posture: 'crouching', balanceError: 0.25, balance: { phase: 'at_risk', supportMarginMeters: -0.012 }, muscles: [] }
            }
        }
    };
}
const response = frame => ({ ok: true, json: async () => frame });
async function show(frame) {
    globalThis.fetch = async () => response(frame);
    await pollWorldState(state);
}
const passed = [];
async function check(name, action) {
    const f = fixture();
    await show(f);
    assert.equal(load('left'), '100 N', text('worldTelemetryLog'));
    await action(f, f.state.articulation);
    passed.push(name);
    console.log('PASS', name);
}
function cleared() {
    for (const side of ['left','right']) {
        assert.equal(load(side),'—');
        assert.equal(heel(side),'—');
        assert.equal(text(side + 'FootLateralChannelValue'),'—');
        for (const key of ['Load','Longitudinal','Lateral']) {
            const node = nodes.get(side + 'Foot' + key + 'Channel');
            assert.equal(node.style.width,'0%');
            assert.ok(!node.classList.contains('negative'));
        }
    }
}
await check('estimates and balance', async () => {
    assert.equal(heel('left'), '80 / 20 N');
    assert.equal(text('leftFootLateralChannelValue'), '60 / 40 N');
    assert.equal(bar.style.width, '30%');
    assert.ok(bar.classList.contains('negative'));
    assert.equal(text('avatarBalance'),'At risk | -12 mm | 25% error');
    assert.equal(text('avatarPosture'),'Crouching');
    assert.equal(text('motorChannelGroundState'),'grounded');
    assert.match(text('footLoadSource'), /WorldSim.*tick 19/);
});
await check('zero and small positive', async (f, a) => {
    assert.equal(load('right'),'0 N');
    assert.equal(heel('right'),'0 / 0 N');
    a.rightFootLoadNewtons = a.rightFootPressure.heelMedialLoadNewtons = 0.05;
    await show(f);
    assert.equal(load('right'),'<1 N');
    assert.equal(heel('right'),'<1 / 0 N');
});
await check('missing region', async (f,a) => {
    delete a.leftFootPressure.heelLateralLoadNewtons;
    await show(f);
    assert.equal(heel('left'),'—');
    assert.equal(text('leftFootLateralChannelValue'),'—');
    assert.equal(load('left'),'100 N');
    assert.equal(load('right'),'0 N');
    assert.equal(bar.style.width,'0%');
    assert.ok(!bar.classList.contains('negative'));
});
await check('host rejected sum', async f => {
    f.support.leftRegionsValid = false;
    await show(f);
    assert.equal(load('left'),'100 N');
    assert.equal(heel('left'),'—');
    assert.equal(heel('right'),'0 / 0 N');
});
await check('invalid numbers', async (f,a) => {
    for (const bad of [null, '0', false, NaN, Infinity, -1, 20001]) {
        a.leftFootPressure.heelMedialLoadNewtons = bad;
        a.rightFootLoadNewtons = bad;
        await show(f);
        assert.equal(heel('left'),'—');
        assert.equal(load('right'),'—');
        assert.equal(load('left'),'100 N');
    }
});
await check('missing articulation', async f => {
    delete f.state.articulation;
    await show(f);
    cleared();
    for (const id of ['avatarPosture','avatarBalance','motorChannelGroundState','muscleTelemetrySummary'])
        assert.equal(text(id),'—');
});
await check('paused sample then reset', async f => {
    f.status = 'stopped';
    f.state.running = false;
    await show(f);
    assert.match(text('footLoadSource'), /paused at tick 19/);
    assert.equal(load('left'),'100 N');
    f.state.worldTick = 0;
    f.state.bodySampleTick = null;
    f.support = null;
    await show(f);
    cleared();
    assert.equal(text('footLoadSource'),'Awaiting body sample');
});
await check('old or stale source', async f => {
    for (const update of [{status:'stale'},{support:null},{support:{...f.support,tick:18}},
        {support:{...f.support,source:'unknown'}},{state:{...f.state,bodySampleTick:18}},
        {state:{...f.state,worldReady:false}}]) {
        await show(f);
        await show({...f,...update});
        cleared();
    }
});
await check('Unity handoff', async f => {
    f.status='external'; f.state.externalWorldActive=true; f.state.running=false;
    await show(f);
    cleared();
    assert.equal(text('worldPresence'),'Unity owns the body');
    assert.equal(text('avatarBrainLink'),'Unity link unknown');
    for (const [id,b] of buttons) if (id.startsWith('[')) assert.ok(b.hidden);
    await show(fixture());
    assert.equal(buttons.get('[data-world-command="reset"]').hidden,false);
});
await check('offline and recovery', async f => {
    await show({available:false});
    cleared();
    await show(f);
    assert.equal(heel('left'),'80 / 20 N');
    globalThis.fetch = async () => { throw Error('offline fixture'); };
    await pollWorldState(state);
    cleared();
    assert.equal(text('footLoadSource'),'WorldSim offline');
});
await check('superseded response and error', async f => {
    for (const fail of [false,true]) {
        let finish;
        globalThis.fetch = () => new Promise((resolve,reject) => {
            finish = () => fail ? reject(Error('late')) : resolve(response(f));
        });
        const old = pollWorldState(state);
        await show(fail ? fixture() : {available:false});
        finish();
        await old;
        if (fail) assert.equal(load('left'),'100 N');
        else cleared();
    }
});
await check('disposed renderer', async () => {
    state.disposed=true;
    await show({available:false});
    assert.equal(load('left'),'100 N');
});
console.log(JSON.stringify({passed, liveWorld:false, browserLayoutTested:false}));
