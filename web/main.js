import { play } from './case.js'
import { table } from './scene.js'
import D from './data.json'
const R = p => p.length ? D.reach[[...p].sort((a, b) => a - b).join('')] : 24.8, SCH = D.cities.map(c => c[5])
play({
  repo: 'next-campus-planner', world: table, look: { exposure: .95, bloom: .1, threshold: 1.4, vignette: .4 }, env: .45, bakeAt: [0, 2, 1.5], first: { flags: [0, 1, 2], now: true }, replay: 'Place three flags',
  views: { intro: t => t ? [[.4, 3.3, 4.2], [0, .45, 0], 52] : [[.5, 2.75, 2.8], [-.95, 1.05, -.05], 50], play: t => t ? [[0, 5.2, 2.9], [0, .1, .3], 50] : [[0, 4.3, 2.3], [0, .35, .48], 50], story: t => t ? [[-.4, 3.4, 4.6], [0, .35, 0], 52] : [[-.4, 2.8, 2.8], [1.0, 1.0, -.05], 50] },
  game(api) {
    let p = []; api.set({ flags: [], now: true })
    const draw = end => { const s = R(p), e = api.html(`<div class="meter"><span>Students within reach</span><b>${s.toFixed(1)}%</b><i><u style="width:${s * 2}%"></u></i></div>` + D.cities.map((c, i) => `<button class="ct ${p.includes(i) ? 'on' : ''}" data-i="${i}" ${end || p.length === 3 && !p.includes(i) ? 'disabled' : ''}><b>${c[0]}</b><small>${SCH[i].toLocaleString('en-IN')} schools on the map</small></button>`).join('')); if (!end) e.querySelectorAll('.ct').forEach(b => b.onclick = () => { const i = +b.dataset.i; p = p.includes(i) ? p.filter(x => x !== i) : [...p, i]; api.set({ flags: p }); api.snd.tone([520 + 70 * p.length]); draw() }) }
    const go = () => { const s = R(p), ok = s > 43.8, ker = p.filter(i => i >= 5 || i === 3).length; draw(true); api.snd[ok ? 'good' : 'bad'](); api.say(ok ? 'The best plan' : `${s.toFixed(1)}% for you, 43.9% is possible`, ok ? 'Chennai, Coimbatore and Vijayawada. You did not trust the school counts, and you were right.' : ker > 1 ? 'You followed the school counts to Kerala. But the map only knows Kerala better: volunteers drew 13 times more schools per person there.' : 'Best are Chennai, Coimbatore and Vijayawada. They stand far apart, and far from the campuses that are already open.'); api.acts([['See the answer', api.story, 'go'], ['Try again', api.again]]) }
    draw(); api.say('Three new campuses', 'A college already teaches in Bengaluru, Hyderabad and Pune. Fewer students come when they live far away. Pins turn yellow when a campus is near. Where do the next three open?'); api.acts([['That is my plan', () => p.length === 3 ? go() : api.say('Three flags, please', `You have placed ${p.length}.`), 'go']], false)
  },
  steps: [
    ['24.8% to 43.9%', 'of students within reach', 'Chennai first, then Coimbatore, then Vijayawada. They lie far apart, so each one finds new students.', { flags: [0, 1, 2] }],
    ['3 cities', 'in one state: my first, wrong answer', 'I counted the schools on the map. It said Thrissur, Kollam and Kozhikode, all in Kerala. I nearly believed it.', { flags: [7, 6, 3] }],
    ['13 times', 'more schools per person on Kerala’s map', 'Kerala does not have 13 times more schools than Tamil Nadu. It has more volunteers who draw maps. The data showed the mappers, not the students.', { flags: [7, 6, 3], now: true }],
    ['34.9%', 'is what the wrong plan really reaches', 'So I scaled the schools of each state to its population. Measured fairly, the first plan loses nine points against the right one.', { flags: [0, 1, 2] }],
    ['2,000', 'other sets of guesses', 'Chennai stays in all plans and Coimbatore in 94%. Vijayawada stays in 69%, so study that one more. Schools, offices and colleges are real map data. <a href="tool/">Open the full board</a> with all 82 cities.', { flags: [0, 1], now: true }]]
})
