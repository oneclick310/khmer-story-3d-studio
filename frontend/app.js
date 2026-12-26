import { KhmerStage3D } from '/stage3d.js';

const EVOLUTION_LABELS = {
  childhood: 'វ័យកុមារភាព',
  youth: 'វ័យលូតលាស់',
  adult: 'វ័យពេញវ័យ',
};

const SOURCE_LABELS = {
  image: 'រូបភាព 3D',
  '3d_stage': 'ម៉ាស៊ីន 3D ផ្ទាល់',
  video: 'វីដេអូផ្ទាល់ខ្លួន',
};

const state = {
  projectId: null,
  title: 'បាយមួយចាន និងពាក្យសួររបស់ម៉ែ',
  aspectRatio: '9:16',
  targetMinutes: 10,
  watermark: 'KC Talk',
  bgm: '/assets/audio/warm_village.mp3',
  bgmVolume: 0.16,
  exportQuality: '720p',
  subtitleStyle: {
    fontSize: 48,
    marginBottomPct: 22,
    highlightColor: '#FFD426',
    textColor: '#FFFFFF',
    outlineColor: '#000000',
    outline: 4.5,
  },
  characterBible: '',
  scenes: [],
  activeIndex: 0,
  presets: null,
  isPlaying: false,
  playAllMode: false,
  simTimer: null,
  simElapsed: 0,
};

const $ = (id) => document.getElementById(id);
let stage3d = null;
let toastTimeout = null;

function showToast(msg, duration = 3200) {
  const el = $('toast');
  el.textContent = msg;
  el.classList.remove('hidden');
  clearTimeout(toastTimeout);
  toastTimeout = setTimeout(() => el.classList.add('hidden'), duration);
}

function formatTime(sec) {
  const s = Math.max(0, Math.floor(sec || 0));
  const m = Math.floor(s / 60);
  const rem = s % 60;
  return `${String(m).padStart(2, '0')}:${String(rem).padStart(2, '0')}`;
}

function getActiveScene() {
  return state.scenes[state.activeIndex] || null;
}

function segmentKhmerClient(text) {
  if (!text) return [];
  if (typeof Intl !== 'undefined' && Intl.Segmenter) {
    const seg = new Intl.Segmenter('km', { granularity: 'word' });
    const raw = [...seg.segment(text)].map((s) => s.segment);
    const out = [];
    const lead = new Set(['«', '"', '(']);
    const trail = new Set(['»', '។', '?', '!', ',', '.', '៖', 'ៗ', ')']);
    let prefix = '';
    for (const tok of raw) {
      if (!tok.trim()) {
        out.push(' ');
        continue;
      }
      if (lead.has(tok)) {
        prefix += tok;
        continue;
      }
      if (trail.has(tok) && out.length) {
        let i = out.length - 1;
        while (i >= 0 && out[i] === ' ') i--;
        if (i >= 0) {
          out[i] += tok;
          continue;
        }
      }
      out.push(prefix + tok);
      prefix = '';
    }
    return out;
  }
  return text.split(/(\s+)/);
}

function buildFallbackTimings(text, duration) {
  const tokens = segmentKhmerClient(text);
  const words = [];
  for (let i = 0; i < tokens.length; i++) {
    if (tokens[i].trim()) {
      words.push({
        word: tokens[i],
        space_after: i + 1 < tokens.length && tokens[i + 1] === ' ',
      });
    }
  }
  if (!words.length) return [];
  const dur = Math.max(2, duration || 5);
  const step = dur / words.length;
  return words.map((w, idx) => ({
    word: w.word,
    start: +(idx * step).toFixed(3),
    end: +((idx + 1) * step).toFixed(3),
    space_after: w.space_after,
  }));
}

function chunkTimings(timings, maxChars) {
  const chunks = [];
  let cur = [];
  let len = 0;
  for (const t of timings) {
    const wLen = t.word.length + (t.space_after ? 1 : 0);
    const endPunct = /[។?!»៖]$/.test(t.word);
    if (cur.length && len + wLen > maxChars) {
      chunks.push(cur);
      cur = [t];
      len = wLen;
    } else {
      cur.push(t);
      len += wLen;
    }
    if (endPunct && len >= maxChars * 0.52) {
      chunks.push(cur);
      cur = [];
      len = 0;
    }
  }
  if (cur.length) chunks.push(cur);
  return chunks;
}

function renderKaraokeAtTime(scene, currentTime) {
  const subEl = $('subtitleLine');
  if (!scene || !scene.narration) {
    subEl.innerHTML = '';
    return;
  }
  const timings =
    scene.timings && scene.timings.length
      ? scene.timings
      : buildFallbackTimings(scene.narration, scene.duration || 6);
  if (!timings.length) {
    subEl.textContent = scene.narration;
    return;
  }

  const maxChars = state.aspectRatio === '16:9' ? 50 : 30;
  const chunks = chunkTimings(timings, maxChars);

  let activeChunk = chunks[0];
  let activeWordIdx = 0;

  for (const ch of chunks) {
    const chStart = ch[0].start;
    const chEnd = ch[ch.length - 1].end + 0.35;
    if (currentTime >= chStart && currentTime <= chEnd) {
      activeChunk = ch;
      break;
    }
    if (currentTime > chEnd) {
      activeChunk = ch;
    }
  }

  for (let i = 0; i < activeChunk.length; i++) {
    if (currentTime >= activeChunk[i].start) {
      activeWordIdx = i;
    }
  }

  const html = activeChunk
    .map((item, idx) => {
      const safe = item.word
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;');
      const sp = item.space_after && idx < activeChunk.length - 1 ? ' ' : '';
      return idx === activeWordIdx
        ? `<span class="kw-active">${safe}</span>${sp}`
        : `${safe}${sp}`;
    })
    .join('');

  subEl.innerHTML = html;
}

function applyKenBurnsTransform(motion, progress01) {
  const img = $('previewImage');
  const p = Math.max(0, Math.min(1, progress01));
  if (motion === 'zoom_out') {
    const s = 1.15 - 0.13 * p;
    img.style.transform = `scale(${s.toFixed(4)})`;
  } else if (motion === 'pan_right') {
    const tx = -4 + 8 * p;
    img.style.transform = `scale(1.12) translateX(${tx.toFixed(2)}%)`;
  } else if (motion === 'pan_left') {
    const tx = 4 - 8 * p;
    img.style.transform = `scale(1.12) translateX(${tx.toFixed(2)}%)`;
  } else if (motion === 'static') {
    img.style.transform = 'scale(1)';
  } else {
    const s = 1.0 + 0.13 * p;
    img.style.transform = `scale(${s.toFixed(4)})`;
  }
}

function updateTotalDurationUI() {
  const totalSec = state.scenes.reduce((acc, sc) => acc + (Number(sc.duration) || 5) + 0.25, 0);
  $('totalDurationLabel').textContent = formatTime(totalSec);
  $('sceneCountBadge').textContent = `${state.scenes.length} ឈុត`;
  $('timelineStats').textContent = `${state.scenes.length} ឈុត • សរុប ${formatTime(totalSec)} • ${state.aspectRatio} • អក្សរខ្មែររត់ Karaoke`;
}

function renderSceneList() {
  const list = $('sceneList');
  list.innerHTML = '';
  state.scenes.forEach((sc, idx) => {
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = `scene-item${idx === state.activeIndex ? ' active' : ''}`;
    btn.setAttribute('role', 'option');
    btn.setAttribute('aria-selected', idx === state.activeIndex ? 'true' : 'false');

    const thumbUrl = sc.imageUrl || '/assets/scenes/scene_kitchen.jpg';
    const hasAudio = Boolean(sc.audioUrl);
    btn.innerHTML = `
      <div class="scene-thumb-wrap">
        <img class="scene-thumb" src="${thumbUrl}" alt="" />
        <span class="scene-idx">${idx + 1}</span>
      </div>
      <div class="scene-body">
        <div class="scene-name">${sc.title || `ឈុតទី ${idx + 1}`}</div>
        <div class="scene-excerpt">${sc.narration || '(មិនទាន់មានអត្ថបទ)'}</div>
        <div class="scene-foot">
          <span>${EVOLUTION_LABELS[sc.evolutionStage] || 'កុមារភាព'} • ${(sc.duration || 5).toFixed(1)}s</span>
          ${hasAudio ? '<span class="audio-pill">● សំឡេងរួច</span>' : '<span>○ មិនទាន់ TTS</span>'}
        </div>
      </div>
    `;
    btn.addEventListener('click', () => selectScene(idx));
    list.appendChild(btn);
  });

  renderTimeline();
  updateTotalDurationUI();
}

function renderTimeline() {
  const track = $('timelineTrack');
  track.innerHTML = '';
  state.scenes.forEach((sc, idx) => {
    const clip = document.createElement('div');
    clip.className = `tl-clip${idx === state.activeIndex ? ' active' : ''}`;
    const widthPx = Math.max(108, Math.min(220, Math.round((sc.duration || 6) * 16)));
    clip.style.width = `${widthPx}px`;
    clip.innerHTML = `
      <div class="tl-top">
        <span>ឈុត ${idx + 1}</span>
        <span class="muted-small">${(sc.duration || 5).toFixed(1)}s</span>
      </div>
      <div class="tl-stage-bar ${sc.evolutionStage || 'childhood'}"></div>
      <div class="tl-sub">${sc.narration || ''}</div>
    `;
    clip.addEventListener('click', () => selectScene(idx));
    track.appendChild(clip);
  });
}

function syncStageMonitor(scene) {
  if (!scene) return;
  const img = $('previewImage');
  const vid = $('previewVideo');
  const cvs = $('stage3dCanvas');

  $('activeSceneLabel').textContent = scene.title || `ឈុតទី ${state.activeIndex + 1}`;
  $('activeEvoBadge').textContent = EVOLUTION_LABELS[scene.evolutionStage] || 'វ័យកុមារភាព';
  $('activeSourceChip').textContent = SOURCE_LABELS[scene.visualSource] || 'រូបភាព 3D';

  // Highlight active evolution step on left bar
  document.querySelectorAll('.arc-step').forEach((el) => {
    el.classList.toggle('active', el.dataset.stage === (scene.evolutionStage || 'childhood'));
  });

  // Quick mode buttons & inspector mode cards
  $('quickModeImageBtn').classList.toggle('active', scene.visualSource === 'image');
  $('quickMode3dBtn').classList.toggle('active', scene.visualSource === '3d_stage');
  $('quickModeVideoBtn').classList.toggle('active', scene.visualSource === 'video');
  document.querySelectorAll('.mode-card').forEach((c) => {
    c.classList.toggle('active', c.dataset.source === scene.visualSource);
  });
  $('capture3dBox').classList.toggle('hidden', scene.visualSource !== '3d_stage');

  if (scene.visualSource === '3d_stage') {
    img.classList.add('hidden');
    vid.classList.add('hidden');
    cvs.classList.remove('hidden');
    if (stage3d) {
      stage3d.active = true;
      resize3DCanvas();
      stage3d.applySceneConfig({
        cameraPreset: scene.cameraPreset,
        lighting: scene.lighting,
        emotion: scene.emotion,
        evolutionStage: scene.evolutionStage,
      });
    }
  } else if (scene.visualSource === 'video' && scene.videoUrl) {
    img.classList.add('hidden');
    cvs.classList.add('hidden');
    vid.classList.remove('hidden');
    if (stage3d) stage3d.active = false;
    if (vid.getAttribute('src') !== scene.videoUrl) {
      vid.src = scene.videoUrl;
    }
  } else {
    vid.classList.add('hidden');
    cvs.classList.add('hidden');
    img.classList.remove('hidden');
    if (stage3d) stage3d.active = false;
    img.src = scene.imageUrl || '/assets/scenes/scene_kitchen.jpg';
    applyKenBurnsTransform(scene.motion, 0.25);
  }

  // Watermark & Subtitle styles
  $('watermarkOverlay').textContent = state.watermark || '';
  const subWrap = $('subtitleOverlay');
  subWrap.style.bottom = `${state.subtitleStyle.marginBottomPct}%`;
  const subLine = $('subtitleLine');
  const previewScale = state.aspectRatio === '16:9' ? 0.5 : 0.43;
  subLine.style.fontSize = `${Math.round(state.subtitleStyle.fontSize * previewScale)}px`;
  subLine.style.setProperty('--sub-highlight', state.subtitleStyle.highlightColor);

  $('sceneDurationLabel').textContent = formatTime(scene.duration || 5);
  renderKaraokeAtTime(scene, 0.15);
}

function syncInspector(scene) {
  if (!scene) return;
  $('sceneTitleInput').value = scene.title || '';
  $('narrationInput').value = scene.narration || '';
  $('charCountLabel').textContent = `${(scene.narration || '').length} អក្សរ`;
  $('voiceSelect').value = scene.voice || 'km-KH-SreymomNeural';

  const rateNum = parseInt((scene.rate || '+0%').replace('%', ''), 10) || 0;
  $('rateRange').value = rateNum;
  $('rateValueLabel').textContent = `${rateNum >= 0 ? '+' : ''}${rateNum}%`;

  const pitchNum = parseInt((scene.pitch || '+0Hz').replace('Hz', ''), 10) || 0;
  $('pitchRange').value = pitchNum;
  $('pitchValueLabel').textContent = `${pitchNum >= 0 ? '+' : ''}${pitchNum}Hz`;

  $('evolutionStageSelect').value = scene.evolutionStage || 'childhood';
  $('cameraPresetSelect').value = scene.cameraPreset || 'over_shoulder';
  $('emotionSelect').value = scene.emotion || 'gentle';
  $('lightingSelect').value = scene.lighting || 'morning_warm';
  $('motionSelect').value = scene.motion || 'zoom_in';
  $('aiPromptInput').value = scene.aiPrompt || '';

  const audioBox = $('sceneAudioBadge');
  if (scene.audioUrl) {
    audioBox.classList.remove('hidden');
    $('sceneAudioSummary').textContent = `សំឡេងខ្មែររួចរាល់ • ${(scene.duration || 0).toFixed(2)} វិនាទី • ${(scene.timings || []).length} ពាក្យ Karaoke`;
  } else {
    audioBox.classList.add('hidden');
  }

  // Highlight active demo thumbnail
  document.querySelectorAll('.demo-thumb-btn').forEach((b) => {
    b.classList.toggle('active', b.dataset.url === scene.imageUrl);
  });
}

function selectScene(index, autoPlay = false) {
  stopPlayback(false);
  state.activeIndex = Math.max(0, Math.min(state.scenes.length - 1, index));
  const scene = getActiveScene();
  renderSceneList();
  syncInspector(scene);
  syncStageMonitor(scene);
  if (autoPlay) {
    playActiveScene();
  }
}

function resize3DCanvas() {
  if (!stage3d) return;
  const frame = $('previewFrame');
  const rect = frame.getBoundingClientRect();
  if (rect.width > 0 && rect.height > 0) {
    stage3d.resize(Math.round(rect.width), Math.round(rect.height));
  }
}

function setAspectRatio(ratio) {
  state.aspectRatio = ratio;
  const frame = $('previewFrame');
  frame.classList.toggle('ratio-9-16', ratio === '9:16');
  frame.classList.toggle('ratio-16-9', ratio === '16:9');
  $('aspect916Btn').classList.toggle('active', ratio === '9:16');
  $('aspect169Btn').classList.toggle('active', ratio === '16:9');

  // Auto-adjust subtitle vertical margin sensibly when toggling orientation
  if (ratio === '16:9' && state.subtitleStyle.marginBottomPct > 16) {
    state.subtitleStyle.marginBottomPct = 10;
    $('subBottomRange').value = 10;
    $('subBottomLabel').textContent = '10%';
  } else if (ratio === '9:16' && state.subtitleStyle.marginBottomPct < 15) {
    state.subtitleStyle.marginBottomPct = 22;
    $('subBottomRange').value = 22;
    $('subBottomLabel').textContent = '22%';
  }

  setTimeout(() => {
    resize3DCanvas();
    syncStageMonitor(getActiveScene());
    updateTotalDurationUI();
  }, 60);
}

/* Playback Engine (Audio + Live Khmer Karaoke + Ken Burns / 3D Mouth Sync + BGM) */
function updatePlayIcons(playing) {
  $('playIcon').classList.toggle('hidden', playing);
  $('pauseIcon').classList.toggle('hidden', !playing);
}

function stopPlayback(resetFullMode = true) {
  state.isPlaying = false;
  if (resetFullMode) state.playAllMode = false;
  clearInterval(state.simTimer);
  const voice = $('voiceAudio');
  const bgm = $('bgmAudio');
  const vid = $('previewVideo');
  voice.pause();
  bgm.pause();
  vid.pause();
  if (stage3d) stage3d.setSpeaking(false);
  updatePlayIcons(false);
}

async function generateSceneTts(scene, silent = false) {
  if (!scene || !scene.narration || !scene.narration.trim()) {
    if (!silent) showToast('សូមសរសេរអត្ថបទនិទានភាសាខ្មែរជាមុនសិន!');
    return null;
  }
  const resp = await fetch('/api/tts/generate', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      text: scene.narration,
      voice: scene.voice || 'km-KH-SreymomNeural',
      rate: scene.rate || '+0%',
      pitch: scene.pitch || '+0Hz',
    }),
  });
  const data = await resp.json();
  if (!resp.ok) throw new Error(data.detail || 'TTS failed');
  scene.audioUrl = data.audioUrl;
  scene.duration = data.duration;
  scene.timings = data.timings;
  return data;
}

async function playActiveScene() {
  const scene = getActiveScene();
  if (!scene) return;

  // Auto-generate real Khmer voiceover if not generated yet!
  if (!scene.audioUrl && scene.narration.trim()) {
    try {
      showToast('កំពុងបង្កើតសំឡេងនិយាយភាសាខ្មែរ...');
      await generateSceneTts(scene, true);
      renderSceneList();
      syncInspector(scene);
    } catch (err) {
      showToast(`មិនអាចបង្កើតសំឡេង៖ ${err.message}`);
    }
  }

  state.isPlaying = true;
  updatePlayIcons(true);
  if (stage3d) stage3d.setSpeaking(true);

  const voice = $('voiceAudio');
  const bgm = $('bgmAudio');
  const vid = $('previewVideo');

  if (scene.visualSource === 'video' && scene.videoUrl) {
    vid.currentTime = 0;
    vid.play().catch(() => {});
  }

  if ($('previewBgmToggle').checked && state.bgm) {
    if (bgm.getAttribute('src') !== state.bgm) bgm.src = state.bgm;
    bgm.volume = state.bgmVolume;
    bgm.play().catch(() => {});
  }

  if (scene.audioUrl) {
    voice.src = scene.audioUrl;
    voice.currentTime = 0;
    voice.play().catch((err) => {
      showToast('ចុច Play ម្តងទៀតដើម្បីបើកសំឡេងក្នុង Browser');
      console.warn(err);
    });
  } else {
    // Simulated timing if empty narration
    state.simElapsed = 0;
    const dur = scene.duration || 5;
    clearInterval(state.simTimer);
    state.simTimer = setInterval(() => {
      state.simElapsed += 0.05;
      const pct = Math.min(100, (state.simElapsed / dur) * 100);
      $('playbackScrubber').value = pct;
      $('currentTimeLabel').textContent = formatTime(state.simElapsed);
      renderKaraokeAtTime(scene, state.simElapsed);
      if (scene.visualSource === 'image') applyKenBurnsTransform(scene.motion, state.simElapsed / dur);
      if (state.simElapsed >= dur) {
        onSceneFinished();
      }
    }, 50);
  }
}

function onSceneFinished() {
  if (state.playAllMode && state.activeIndex + 1 < state.scenes.length) {
    selectScene(state.activeIndex + 1, true);
  } else {
    stopPlayback(true);
  }
}

/* Batch Generate All Khmer TTS */
async function batchGenerateAllTts() {
  const btn = $('batchTtsBtn');
  btn.disabled = true;
  const orig = btn.textContent;
  btn.textContent = 'កំពុងបង្កើតសំឡេង...';
  try {
    const resp = await fetch('/api/tts/batch', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ scenes: state.scenes }),
    });
    const data = await resp.json();
    if (!resp.ok) throw new Error(data.detail || 'Batch TTS failed');
    const byId = new Map(data.results.map((r) => [r.id, r]));
    state.scenes.forEach((sc) => {
      const r = byId.get(sc.id);
      if (r && !r.skipped) {
        sc.audioUrl = r.audioUrl;
        sc.duration = r.duration;
        sc.timings = r.timings;
      }
    });
    renderSceneList();
    syncInspector(getActiveScene());
    syncStageMonitor(getActiveScene());
    showToast(`បង្កើតសំឡេងភាសាខ្មែរ & អក្សររត់រួចរាល់ទាំង ${state.scenes.length} ឈុត!`);
  } catch (err) {
    showToast(`បរាជ័យ៖ ${err.message}`);
  } finally {
    btn.disabled = false;
    btn.textContent = orig;
  }
}

/* Upload helper */
async function uploadBlobOrFile(blobOrFile, filename) {
  const fd = new FormData();
  fd.append('file', blobOrFile, filename || blobOrFile.name || 'upload.bin');
  const resp = await fetch('/api/upload', { method: 'POST', body: fd });
  const data = await resp.json();
  if (!resp.ok) throw new Error(data.detail || 'Upload failed');
  return data;
}

/* Capture live animated 3D Three.js clip and attach to active scene */
async function capture3dClipForActiveScene() {
  const scene = getActiveScene();
  if (!scene || !stage3d) return;
  const btn = $('capture3dClipBtn');
  btn.disabled = true;
  $('recordingBadge').classList.remove('hidden');
  stage3d.setSpeaking(true);
  try {
    const durMs = Math.min(6000, Math.max(3000, Math.round((scene.duration || 4) * 1000)));
    const webmBlob = await stage3d.captureAnimatedClip(durMs);
    const up = await uploadBlobOrFile(webmBlob, `stage3d_${scene.id}.webm`);
    scene.videoUrl = up.url;
    scene.visualSource = 'video';
    renderSceneList();
    syncInspector(scene);
    syncStageMonitor(scene);
    showToast('បានថតចលនា 3D ដាក់ចូលឈុតរួចរាល់ (រួចរាល់សម្រាប់ Export MP4)!');
  } catch (err) {
    showToast(`មិនអាចថតឈុត 3D៖ ${err.message}`);
  } finally {
    stage3d.setSpeaking(false);
    $('recordingBadge').classList.add('hidden');
    btn.disabled = false;
  }
}

/* Export Full MP4 Video via FFmpeg Backend */
async function startMp4Export() {
  stopPlayback(true);
  const modal = $('exportModal');
  modal.classList.remove('hidden');
  $('exportResultBox').classList.add('hidden');
  $('exportProgressBar').style.width = '4%';
  $('exportProgressPct').textContent = '4%';
  $('exportStatusText').textContent = 'កំពុងត្រៀមឈុតឆាក និងចាប់យករូបភាព 3D...';

  // If any scene is in live `3d_stage` mode without a recorded clip, capture a crisp 3D snapshot automatically!
  const exportScenes = [];
  for (const sc of state.scenes) {
    const copy = { ...sc };
    if (copy.visualSource === '3d_stage' && stage3d) {
      try {
        stage3d.active = true;
        stage3d.applySceneConfig({
          cameraPreset: copy.cameraPreset,
          lighting: copy.lighting,
          emotion: copy.emotion,
          evolutionStage: copy.evolutionStage,
        });
        const dataUrl = stage3d.captureSnapshotDataUrl();
        const blob = await (await fetch(dataUrl)).blob();
        const up = await uploadBlobOrFile(blob, `snap3d_${copy.id}.jpg`);
        copy.imageUrl = up.url;
        copy.visualSource = 'image';
      } catch (e) {
        copy.visualSource = 'image';
      }
    }
    exportScenes.push(copy);
  }
  syncStageMonitor(getActiveScene());

  try {
    const resp = await fetch('/api/render/start', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        scenes: exportScenes,
        options: {
          aspectRatio: state.aspectRatio,
          quality: state.exportQuality,
          watermark: state.watermark,
          bgm: state.bgm,
          bgmVolume: state.bgmVolume,
          subtitleStyle: state.subtitleStyle,
        },
      }),
    });
    const job = await resp.json();
    if (!resp.ok) throw new Error(job.detail || 'Render start failed');

    pollRenderJob(job.jobId);
  } catch (err) {
    $('exportStatusText').textContent = `បរាជ័យ៖ ${err.message}`;
  }
}

async function pollRenderJob(jobId) {
  const timer = setInterval(async () => {
    try {
      const resp = await fetch(`/api/render/${jobId}`);
      const job = await resp.json();
      const pct = Math.min(100, Math.max(0, job.progress || 0));
      $('exportProgressBar').style.width = `${pct}%`;
      $('exportProgressPct').textContent = `${pct}%`;
      $('exportStatusText').textContent = job.message || 'កំពុងផលិតវីដេអូ...';

      if (job.status === 'completed') {
        clearInterval(timer);
        $('exportDetailMeta').textContent = `${job.width}×${job.height} MP4 • ${formatTime(job.duration)} • ${job.sizeMb} MB`;
        $('exportedVideoPlayer').src = job.videoUrl;
        $('downloadMp4Link').href = job.downloadUrl;
        $('exportResultBox').classList.remove('hidden');
        showToast('ផលិតវីដេអូ MP4 រួចរាល់ហើយ!');
      } else if (job.status === 'failed') {
        clearInterval(timer);
        showToast(job.message || 'Render មានបញ្ហា');
      }
    } catch (err) {
      clearInterval(timer);
      $('exportStatusText').textContent = `ដាច់ការតភ្ជាប់៖ ${err.message}`;
    }
  }, 900);
}

/* Load Story Data into Studio */
function loadStoryIntoStudio(story) {
  stopPlayback(true);
  state.title = story.title || 'រឿងនិទាន 3D ខ្មែរ';
  state.aspectRatio = story.aspectRatio || state.aspectRatio;
  state.targetMinutes = story.targetMinutes || 10;
  state.watermark = story.watermark !== undefined ? story.watermark : state.watermark;
  state.bgm = story.bgm !== undefined ? story.bgm : state.bgm;
  state.bgmVolume = story.bgmVolume !== undefined ? story.bgmVolume : state.bgmVolume;
  state.characterBible = story.characterBible || state.characterBible;
  state.scenes = story.scenes || [];
  state.activeIndex = 0;

  $('projectTitleInput').value = state.title;
  $('targetMinutesSelect').value = String([1, 5, 10, 12, 15].includes(state.targetMinutes) ? state.targetMinutes : 10);
  $('watermarkInput').value = state.watermark;
  $('bgmSelect').value = state.bgm;
  $('bgmVolumeRange').value = Math.round(state.bgmVolume * 100);
  $('bgmVolumeLabel').textContent = `${Math.round(state.bgmVolume * 100)}%`;

  setAspectRatio(state.aspectRatio);
  renderSceneList();
  syncInspector(getActiveScene());
  syncStageMonitor(getActiveScene());
}

/* Wire Events */
function bindEvents() {
  // Voice Audio playback sync -> Live Yellow Khmer Karaoke + Ken Burns
  const voice = $('voiceAudio');
  voice.addEventListener('timeupdate', () => {
    const scene = getActiveScene();
    if (!scene) return;
    const dur = voice.duration || scene.duration || 5;
    const t = voice.currentTime || 0;
    $('currentTimeLabel').textContent = formatTime(t);
    $('sceneDurationLabel').textContent = formatTime(dur);
    $('playbackScrubber').value = Math.min(100, (t / dur) * 100);
    renderKaraokeAtTime(scene, t);
    if (scene.visualSource === 'image') {
      applyKenBurnsTransform(scene.motion, t / dur);
    }
  });
  voice.addEventListener('ended', onSceneFinished);

  // Scrubber manual seek
  $('playbackScrubber').addEventListener('input', (e) => {
    const scene = getActiveScene();
    if (!scene) return;
    const pct = Number(e.target.value) / 100;
    const dur = voice.duration || scene.duration || 5;
    const targetT = pct * dur;
    if (scene.audioUrl && voice.src) {
      voice.currentTime = targetT;
    }
    $('currentTimeLabel').textContent = formatTime(targetT);
    renderKaraokeAtTime(scene, targetT);
    if (scene.visualSource === 'image') applyKenBurnsTransform(scene.motion, pct);
  });

  // Transport controls
  $('playSceneBtn').addEventListener('click', () => {
    if (state.isPlaying) {
      stopPlayback(true);
    } else {
      state.playAllMode = false;
      playActiveScene();
    }
  });
  $('playAllBtn').addEventListener('click', () => {
    state.playAllMode = true;
    playActiveScene();
  });
  $('prevSceneBtn').addEventListener('click', () => selectScene(state.activeIndex - 1));
  $('nextSceneBtn').addEventListener('click', () => selectScene(state.activeIndex + 1));

  // Aspect Ratio toggle
  $('aspect916Btn').addEventListener('click', () => setAspectRatio('9:16'));
  $('aspect169Btn').addEventListener('click', () => setAspectRatio('16:9'));
  $('projectTitleInput').addEventListener('input', (e) => {
    state.title = e.target.value;
  });
  $('targetMinutesSelect').addEventListener('change', (e) => {
    state.targetMinutes = Number(e.target.value);
  });

  // Inspector Tabs
  document.querySelectorAll('.tab-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('.tab-btn').forEach((b) => b.classList.remove('active'));
      document.querySelectorAll('.tab-pane').forEach((p) => p.classList.remove('active'));
      btn.classList.add('active');
      $(`tab-${btn.dataset.tab}`).classList.add('active');
    });
  });

  // Scene script & voice fields
  $('sceneTitleInput').addEventListener('input', (e) => {
    const sc = getActiveScene();
    if (!sc) return;
    sc.title = e.target.value;
    $('activeSceneLabel').textContent = sc.title || `ឈុតទី ${state.activeIndex + 1}`;
    renderSceneList();
  });

  $('narrationInput').addEventListener('input', (e) => {
    const sc = getActiveScene();
    if (!sc) return;
    sc.narration = e.target.value;
    sc.audioUrl = '';
    sc.timings = [];
    sc.duration = Math.max(4, +(sc.narration.length / 14.5).toFixed(1));
    $('charCountLabel').textContent = `${sc.narration.length} អក្សរ`;
    renderKaraokeAtTime(sc, 0.15);
    renderSceneList();
  });

  $('voiceSelect').addEventListener('change', (e) => {
    const sc = getActiveScene();
    if (!sc) return;
    sc.voice = e.target.value;
    sc.audioUrl = '';
  });

  $('rateRange').addEventListener('input', (e) => {
    const v = Number(e.target.value);
    const str = `${v >= 0 ? '+' : ''}${v}%`;
    $('rateValueLabel').textContent = str;
    const sc = getActiveScene();
    if (sc) {
      sc.rate = str;
      sc.audioUrl = '';
    }
  });

  $('pitchRange').addEventListener('input', (e) => {
    const v = Number(e.target.value);
    const str = `${v >= 0 ? '+' : ''}${v}Hz`;
    $('pitchValueLabel').textContent = str;
    const sc = getActiveScene();
    if (sc) {
      sc.pitch = str;
      sc.audioUrl = '';
    }
  });

  $('generateSceneTtsBtn').addEventListener('click', async () => {
    const sc = getActiveScene();
    const btn = $('generateSceneTtsBtn');
    btn.disabled = true;
    const orig = btn.textContent;
    btn.textContent = 'កំពុងបង្កើតសំឡេងខ្មែរ...';
    try {
      await generateSceneTts(sc);
      renderSceneList();
      syncInspector(sc);
      syncStageMonitor(sc);
      showToast('បង្កើតសំឡេងខ្មែរ & អក្សររត់រួចរាល់! កំពុងចាក់សាកល្បង...');
      playActiveScene();
    } catch (err) {
      showToast(`បរាជ័យ៖ ${err.message}`);
    } finally {
      btn.disabled = false;
      btn.textContent = orig;
    }
  });

  // Visual source mode switchers (toolbar + inspector)
  const setSourceMode = (src) => {
    const sc = getActiveScene();
    if (!sc) return;
    sc.visualSource = src;
    syncStageMonitor(sc);
  };
  $('quickModeImageBtn').addEventListener('click', () => setSourceMode('image'));
  $('quickMode3dBtn').addEventListener('click', () => setSourceMode('3d_stage'));
  $('quickModeVideoBtn').addEventListener('click', () => setSourceMode('video'));
  document.querySelectorAll('.mode-card').forEach((card) => {
    card.addEventListener('click', () => setSourceMode(card.dataset.source));
  });

  // 3D Evolution, Camera, Emotion, Lighting, Motion
  $('evolutionStageSelect').addEventListener('change', (e) => {
    const sc = getActiveScene();
    if (!sc) return;
    sc.evolutionStage = e.target.value;
    syncStageMonitor(sc);
    renderSceneList();
  });
  $('cameraPresetSelect').addEventListener('change', (e) => {
    const sc = getActiveScene();
    if (!sc) return;
    sc.cameraPreset = e.target.value;
    syncStageMonitor(sc);
  });
  $('emotionSelect').addEventListener('change', (e) => {
    const sc = getActiveScene();
    if (!sc) return;
    sc.emotion = e.target.value;
    syncStageMonitor(sc);
  });
  $('lightingSelect').addEventListener('change', (e) => {
    const sc = getActiveScene();
    if (!sc) return;
    sc.lighting = e.target.value;
    syncStageMonitor(sc);
  });
  $('motionSelect').addEventListener('change', (e) => {
    const sc = getActiveScene();
    if (!sc) return;
    sc.motion = e.target.value;
    applyKenBurnsTransform(sc.motion, 0.35);
  });
  $('aiPromptInput').addEventListener('input', (e) => {
    const sc = getActiveScene();
    if (sc) sc.aiPrompt = e.target.value;
  });

  $('capture3dClipBtn').addEventListener('click', capture3dClipForActiveScene);

  // Media Upload (Image or MP4/WebM)
  $('mediaUploadInput').addEventListener('change', async (e) => {
    const file = e.target.files?.[0];
    const sc = getActiveScene();
    if (!file || !sc) return;
    try {
      showToast('កំពុង Upload ឯកសារ...');
      const up = await uploadBlobOrFile(file, file.name);
      if (up.kind === 'video') {
        sc.videoUrl = up.url;
        sc.visualSource = 'video';
      } else {
        sc.imageUrl = up.url;
        sc.visualSource = 'image';
      }
      renderSceneList();
      syncStageMonitor(sc);
      showToast('បញ្ចូលរូប/វីដេអូរួចរាល់!');
    } catch (err) {
      showToast(`Upload បរាជ័យ៖ ${err.message}`);
    }
    e.target.value = '';
  });

  // AI 3D Image Generator
  $('generateAiImageBtn').addEventListener('click', async () => {
    const sc = getActiveScene();
    if (!sc) return;
    const key = $('geminiApiKeyInput').value.trim() || localStorage.getItem('khmer_studio_gemini_key') || '';
    if (!key) {
      showToast('សូមបញ្ចូល Gemini API Key ក្នុងផ្ទាំង «អក្សររត់ & ភ្លេង» ជាមុនសិន!');
      document.querySelector('[data-tab="style"]').click();
      return;
    }
    const btn = $('generateAiImageBtn');
    btn.disabled = true;
    const orig = btn.textContent;
    btn.textContent = 'កំពុងបង្កើតរូប 3D ដោយ AI...';
    try {
      const resp = await fetch('/api/ai/image', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          apiKey: key,
          prompt: sc.aiPrompt || sc.narration,
          characterBible: state.characterBible,
          evolutionStage: sc.evolutionStage,
          aspectRatio: state.aspectRatio,
        }),
      });
      const data = await resp.json();
      if (!resp.ok) throw new Error(data.detail || 'AI image failed');
      sc.imageUrl = data.imageUrl;
      sc.visualSource = 'image';
      renderSceneList();
      syncStageMonitor(sc);
      showToast('បង្កើតរូបភាព 3D ថ្មីរួចរាល់!');
    } catch (err) {
      showToast(`AI Image បរាជ័យ៖ ${err.message}`);
    } finally {
      btn.disabled = false;
      btn.textContent = orig;
    }
  });

  // Subtitle, Watermark, BGM & API Key controls
  $('watermarkInput').addEventListener('input', (e) => {
    state.watermark = e.target.value;
    $('watermarkOverlay').textContent = state.watermark;
  });
  $('subFontSizeRange').addEventListener('input', (e) => {
    state.subtitleStyle.fontSize = Number(e.target.value);
    $('subFontSizeLabel').textContent = `${state.subtitleStyle.fontSize}px`;
    syncStageMonitor(getActiveScene());
  });
  $('subBottomRange').addEventListener('input', (e) => {
    state.subtitleStyle.marginBottomPct = Number(e.target.value);
    $('subBottomLabel').textContent = `${state.subtitleStyle.marginBottomPct}%`;
    syncStageMonitor(getActiveScene());
  });
  $('highlightColorInput').addEventListener('input', (e) => {
    state.subtitleStyle.highlightColor = e.target.value;
    syncStageMonitor(getActiveScene());
  });
  $('exportQualitySelect').addEventListener('change', (e) => {
    state.exportQuality = e.target.value;
  });
  $('bgmSelect').addEventListener('change', (e) => {
    state.bgm = e.target.value;
  });
  $('bgmVolumeRange').addEventListener('input', (e) => {
    const pct = Number(e.target.value);
    state.bgmVolume = pct / 100;
    $('bgmVolumeLabel').textContent = `${pct}%`;
    $('bgmAudio').volume = state.bgmVolume;
  });
  $('bgmUploadInput').addEventListener('change', async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    try {
      const up = await uploadBlobOrFile(file, file.name);
      state.bgm = up.url;
      const opt = document.createElement('option');
      opt.value = up.url;
      opt.textContent = `ភ្លេងផ្ទាល់ខ្លួន (${file.name})`;
      $('bgmSelect').appendChild(opt);
      $('bgmSelect').value = up.url;
      showToast('បញ្ចូលភ្លេង BGM រួចរាល់!');
    } catch (err) {
      showToast(`បរាជ័យ៖ ${err.message}`);
    }
    e.target.value = '';
  });

  const savedKey = localStorage.getItem('khmer_studio_gemini_key') || '';
  $('geminiApiKeyInput').value = savedKey;
  $('aiModalKeyInput').value = savedKey;
  $('geminiApiKeyInput').addEventListener('input', (e) => {
    localStorage.setItem('khmer_studio_gemini_key', e.target.value.trim());
    $('aiModalKeyInput').value = e.target.value.trim();
  });

  // Scene CRUD
  $('addSceneBtn').addEventListener('click', () => {
    const n = state.scenes.length + 1;
    state.scenes.push({
      id: `scene_${Date.now()}`,
      title: `ឈុតទី ${n}`,
      narration: 'សរសេរអត្ថបទរឿងនិទានភាសាខ្មែរសម្រាប់ឈុតថ្មីនេះ...',
      voice: 'km-KH-SreymomNeural',
      rate: '+0%',
      pitch: '+0Hz',
      visualSource: 'image',
      imageUrl: '/assets/scenes/scene_kitchen.jpg',
      videoUrl: '',
      motion: 'zoom_in',
      cameraPreset: 'over_shoulder',
      lighting: 'morning_warm',
      emotion: 'gentle',
      evolutionStage: n > 4 ? 'adult' : 'childhood',
      aiPrompt: '',
      audioUrl: '',
      duration: 5.0,
      timings: [],
    });
    selectScene(state.scenes.length - 1);
  });

  $('duplicateSceneBtn').addEventListener('click', () => {
    const sc = getActiveScene();
    if (!sc) return;
    const copy = { ...sc, id: `scene_${Date.now()}`, title: `${sc.title} (ចម្លង)` };
    state.scenes.splice(state.activeIndex + 1, 0, copy);
    selectScene(state.activeIndex + 1);
  });

  $('moveUpBtn').addEventListener('click', () => {
    if (state.activeIndex <= 0) return;
    const arr = state.scenes;
    [arr[state.activeIndex - 1], arr[state.activeIndex]] = [arr[state.activeIndex], arr[state.activeIndex - 1]];
    selectScene(state.activeIndex - 1);
  });

  $('moveDownBtn').addEventListener('click', () => {
    if (state.activeIndex >= state.scenes.length - 1) return;
    const arr = state.scenes;
    [arr[state.activeIndex + 1], arr[state.activeIndex]] = [arr[state.activeIndex], arr[state.activeIndex + 1]];
    selectScene(state.activeIndex + 1);
  });

  $('deleteSceneBtn').addEventListener('click', () => {
    if (state.scenes.length <= 1) {
      showToast('ត្រូវមានយ៉ាងតិច ១ ឈុតក្នុងគម្រោង!');
      return;
    }
    state.scenes.splice(state.activeIndex, 1);
    selectScene(Math.max(0, state.activeIndex - 1));
  });

  // Topbar Buttons
  $('batchTtsBtn').addEventListener('click', batchGenerateAllTts);
  $('exportMp4Btn').addEventListener('click', startMp4Export);
  $('saveProjectBtn').addEventListener('click', async () => {
    try {
      const resp = await fetch('/api/projects/save', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          id: state.projectId,
          title: state.title,
          data: {
            aspectRatio: state.aspectRatio,
            targetMinutes: state.targetMinutes,
            watermark: state.watermark,
            bgm: state.bgm,
            bgmVolume: state.bgmVolume,
            subtitleStyle: state.subtitleStyle,
            scenes: state.scenes,
          },
        }),
      });
      const saved = await resp.json();
      state.projectId = saved.id;
      showToast(`បានរក្សាទុកគម្រោង «${saved.title}» រួចរាល់!`);
    } catch (err) {
      showToast(`រក្សាទុកបរាជ័យ៖ ${err.message}`);
    }
  });

  // Story Modal
  $('openStoryModalBtn').addEventListener('click', () => $('storyModal').classList.remove('hidden'));
  $('closeStoryModalBtn').addEventListener('click', () => $('storyModal').classList.add('hidden'));
  $('closeExportModalBtn').addEventListener('click', () => $('exportModal').classList.add('hidden'));

  document.querySelectorAll('.modal-tab').forEach((t) => {
    t.addEventListener('click', () => {
      document.querySelectorAll('.modal-tab').forEach((x) => x.classList.remove('active'));
      document.querySelectorAll('.modal-pane').forEach((x) => x.classList.remove('active'));
      t.classList.add('active');
      $(`mtab-${t.dataset.mtab}`).classList.add('active');
    });
  });

  document.querySelectorAll('.load-template-btn').forEach((b) => {
    b.addEventListener('click', async () => {
      const mins = Number(b.dataset.minutes);
      try {
        showToast(`កំពុងផ្ទុកគម្រោង ${mins} នាទី...`);
        const resp = await fetch(`/api/templates/${mins}`);
        const story = await resp.json();
        loadStoryIntoStudio(story);
        $('storyModal').classList.add('hidden');
        showToast(`បានផ្ទុកគម្រោង ${story.scenes.length} ឈុតរួចរាល់!`);
      } catch (err) {
        showToast(`បរាជ័យ៖ ${err.message}`);
      }
    });
  });

  $('runSplitScriptBtn').addEventListener('click', async () => {
    const script = $('rawScriptInput').value.trim();
    if (!script) {
      showToast('សូមបិទភ្ជាប់អត្ថបទរឿងជាភាសាខ្មែរជាមុនសិន!');
      return;
    }
    try {
      const resp = await fetch('/api/story/split', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          script,
          targetMinutes: state.targetMinutes,
          defaultMode: $('splitModeSelect').value,
        }),
      });
      const data = await resp.json();
      loadStoryIntoStudio({
        title: state.title,
        aspectRatio: state.aspectRatio,
        targetMinutes: state.targetMinutes,
        scenes: data.scenes,
      });
      $('storyModal').classList.add('hidden');
      showToast(`បានបំបែកសាច់រឿងជា ${data.count} ឈុតដោយស្វ័យប្រវត្តិ!`);
    } catch (err) {
      showToast(`បរាជ័យ៖ ${err.message}`);
    }
  });

  $('runAiStoryBtn').addEventListener('click', async () => {
    const topic = $('aiTopicInput').value.trim();
    const key = $('aiModalKeyInput').value.trim();
    const mins = Number($('aiMinutesSelect').value);
    if (!topic || !key) {
      showToast('សូមបញ្ចូលប្រធានបទ និង Gemini API Key!');
      return;
    }
    localStorage.setItem('khmer_studio_gemini_key', key);
    $('geminiApiKeyInput').value = key;
    const btn = $('runAiStoryBtn');
    btn.disabled = true;
    const orig = btn.textContent;
    btn.textContent = 'AI កំពុងនិពន្ធសាច់រឿងខ្មែរ...';
    try {
      const resp = await fetch('/api/ai/story', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          apiKey: key,
          topic,
          targetMinutes: mins,
          aspectRatio: state.aspectRatio,
        }),
      });
      const data = await resp.json();
      if (!resp.ok) throw new Error(data.detail || 'AI story failed');
      loadStoryIntoStudio(data);
      $('storyModal').classList.add('hidden');
      showToast(`AI បាននិពន្ធសាច់រឿង ${data.scenes.length} ឈុតរួចរាល់!`);
    } catch (err) {
      showToast(`AI Story បរាជ័យ៖ ${err.message}`);
    } finally {
      btn.disabled = false;
      btn.textContent = orig;
    }
  });

  window.addEventListener('resize', resize3DCanvas);
}

async function init() {
  try {
    stage3d = new KhmerStage3D($('stage3dCanvas'));
  } catch (err) {
    console.warn('WebGL 3D stage fallback:', err);
  }

  bindEvents();

  const resp = await fetch('/api/presets');
  state.presets = await resp.json();

  // Populate demo 3D scene gallery thumbnails
  const gallery = $('demoGallery');
  gallery.innerHTML = '';
  for (const item of state.presets.demoScenes) {
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'demo-thumb-btn';
    b.dataset.url = item.url;
    b.title = item.label;
    b.innerHTML = `<img src="${item.url}" alt="${item.label}" />`;
    b.addEventListener('click', () => {
      const sc = getActiveScene();
      if (!sc) return;
      sc.imageUrl = item.url;
      sc.visualSource = 'image';
      renderSceneList();
      syncInspector(sc);
      syncStageMonitor(sc);
    });
    gallery.appendChild(b);
  }

  loadStoryIntoStudio(state.presets.demoStory);
}

init();
