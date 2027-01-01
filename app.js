const DATA = window.SITE_DATA;
const loadedImages = {};
let activeLightboxItems = [];
let activeLightboxIndex = 0;

/* Technical CAD Blueprint SVGs for Private / Archived Projects */
function getBlueprintSVG(type) {
    const svgs = {
        power: `<svg viewBox="0 0 240 120" fill="none" stroke="currentColor" stroke-width="1.8">
            <line x1="15" y1="108" x2="225" y2="108" stroke="#E5B842" stroke-dasharray="4 4"/>
            <path d="M120 14 L100 108 M120 14 L140 108 M104 90 L136 90 M108 70 L132 70 M112 50 L128 50"/>
            <path d="M84 36 L156 36 M90 56 L150 56 M106 36 L120 14 L134 36"/>
            <path d="M108 70 L136 90 M132 70 L104 90 M112 50 L132 70 M128 50 L108 70" opacity="0.65"/>
            <path d="M15 44 Q50 58 84 36 M156 36 Q190 58 225 44" stroke="#FF8C00" stroke-width="1.5"/>
            <path d="M15 64 Q52 76 90 56 M150 56 Q188 76 225 64" stroke="#FF8C00" stroke-width="1.5"/>
        </svg>`,
        building: `<svg viewBox="0 0 240 120" fill="none" stroke="currentColor" stroke-width="1.7">
            <line x1="25" y1="106" x2="215" y2="106" stroke="#E5B842"/>
            <rect x="64" y="20" width="112" height="86" rx="2"/>
            <line x1="64" y1="42" x2="176" y2="42" stroke-dasharray="3 3"/>
            <line x1="64" y1="64" x2="176" y2="64" stroke-dasharray="3 3"/>
            <line x1="64" y1="86" x2="176" y2="86" stroke-dasharray="3 3"/>
            <rect x="78" y="27" width="16" height="10" stroke="#E5B842"/>
            <rect x="112" y="27" width="16" height="10" stroke="#E5B842"/>
            <rect x="146" y="27" width="16" height="10" stroke="#E5B842"/>
            <rect x="78" y="49" width="16" height="10"/><rect x="112" y="49" width="16" height="10"/><rect x="146" y="49" width="16" height="10"/>
            <rect x="78" y="71" width="16" height="10"/><rect x="112" y="71" width="16" height="10"/><rect x="146" y="71" width="16" height="10"/>
            <rect x="108" y="88" width="24" height="18" stroke="#FF8C00"/>
        </svg>`,
        structural: `<svg viewBox="0 0 240 120" fill="none" stroke="currentColor" stroke-width="1.7">
            <polygon points="120,16 196,42 120,68 44,42" stroke="#00E5FF"/>
            <polygon points="120,44 196,70 120,96 44,70" stroke="#E5B842" opacity="0.85"/>
            <line x1="120" y1="16" x2="120" y2="106"/><line x1="196" y1="42" x2="196" y2="96"/>
            <line x1="44" y1="42" x2="44" y2="96"/><line x1="120" y1="68" x2="120" y2="112" stroke="#FF8C00"/>
            <circle cx="120" cy="16" r="3" fill="#FF8C00"/><circle cx="196" cy="42" r="3" fill="#00E5FF"/>
            <circle cx="44" cy="42" r="3" fill="#00E5FF"/><circle cx="120" cy="68" r="3" fill="#E5B842"/>
        </svg>`,
        sewage: `<svg viewBox="0 0 240 120" fill="none" stroke="currentColor" stroke-width="1.8">
            <path d="M18 34 Q80 42 135 50 T222 66" stroke="#E5B842" stroke-dasharray="5 4"/>
            <line x1="25" y1="78" x2="215" y2="96" stroke="#00E5FF" stroke-width="3"/>
            <line x1="25" y1="86" x2="215" y2="104" stroke="#00E5FF" stroke-width="1.5" opacity="0.6"/>
            <rect x="52" y="38" width="16" height="44" stroke="#FF8C00"/>
            <rect x="122" y="48" width="16" height="41" stroke="#FF8C00"/>
            <rect x="184" y="58" width="16" height="37" stroke="#FF8C00"/>
        </svg>`,
        road: `<svg viewBox="0 0 240 120" fill="none" stroke="currentColor" stroke-width="1.8">
            <path d="M55 108 Q95 60 112 20 M185 108 Q145 60 128 20"/>
            <path d="M120 108 L120 20" stroke="#E5B842" stroke-dasharray="8 6"/>
        </svg>`
    };
    return svgs[type] || svgs.road;
}

const CASE_STUDIES = {
    'reports-system': {
        badge: '📄 دراسة حالة حقيقية',
        title: 'منظومة أتمتة التقارير الهندسية وطلبات الـ RFI',
        subtitle: 'نموذج عملي لمشروع خطوط كهرباء (OHTL) — قابل للتفصيل على قوالب أي شركة',
        problem: 'كانت فرق الإشراف تقضي ساعات يومياً في جمع صور الموقع، ضبط مقاساتها داخل خلايا إكسل دون تشويه، وتكرار إعداد التقارير اليومية والأسبوعية والشهرية وطلبات الفحص والاستلام (RFI) يدوياً مع احتمالية الأخطاء والتكرار.',
        solution: 'بناء منظومة محلية تعمل 100% بدون إنترنت (Excel + Word + PDF) تعتمد على إدخال يومي واحد فقط: تنسّق الصور تلقائياً داخل القالب الرسمي، تحدّث لوحة التتبع وسجل المخاطر، وتصدر تقارير وملفات PDF وRFI جاهزة للطباعة والأرشفة بالتاريخ.',
        result: 'اختصار نحو 90% من وقت الإعداد والروتين اليومي، ضمان خصوصية تامة لبيانات الشركة على جهاز العميل فقط، وقابلية كاملة لإعادة التفصيل على شعارات وجداول أي شركة مقاولات أو مكتب هندسي.',
        requestType: 'أتمتة أعمال وبناء نظام مخصص'
    }
};

/* 1. Render Smart Systems */
function renderSystems() {
    const container = document.getElementById('systems-container');
    const source = getTrafficSource();
    container.innerHTML = DATA.systems.map((sys, idx) => {
        const waMsg = source ? `${sys.waMsg}\n🔹 المصدر: ${source}` : sys.waMsg;
        return `
        <article class="spotlight-card system-card">
            <div>
                <button type="button" class="media-trigger" onclick="openLightbox('systems', ${idx})" aria-label="تكبير صورة ${sys.title}">
                    <span class="sys-badge ${sys.badgeColor || 'cyan'}">${sys.badge}</span>
                    <span class="zoom-hint">🔍 تكبير الواجهة</span>
                    <img src="${sys.image}" alt="${sys.title}" width="640" height="360" loading="lazy" decoding="async" onload="loadedImages['${sys.id}']=true">
                </button>
                <div class="system-body">
                    <div>
                        <span class="sys-tag">${sys.tag}</span>
                        <h3>${sys.title}</h3>
                        <div class="sys-sub">${sys.subtitle}</div>
                        <p>${sys.description}</p>
                        <ul class="sys-features">
                            ${sys.features.map(f => `<li>${f}</li>`).join('')}
                        </ul>
                    </div>
                    <div>
                        <a href="https://wa.me/${DATA.whatsappNumber}?text=${encodeURIComponent(waMsg)}" target="_blank" rel="noopener noreferrer" class="btn ${sys.badgeColor === 'cyan' ? 'btn-cyan' : 'btn-gold'}" style="width:100%;">
                            💬 ${sys.ctaText}
                        </a>
                        ${CASE_STUDIES[sys.id] ? `<button type="button" class="sys-secondary-btn" onclick="openCaseStudy('${sys.id}')">📖 دراسة حالة: المشكلة ← الحل ← النتيجة</button>` : ''}
                    </div>
                </div>
            </div>
        </article>
    `;
    }).join('');
}

/* 2. Render Channel Videos (With Real YouTube Thumbnails & Popup Player) */
function renderVideos(filter) {
    const container = document.getElementById('videos-container');
    const list = filter === 'all' ? DATA.videos : DATA.videos.filter(v => v.category === filter);
    container.classList.toggle('grid-2x2', list.length === 4);
    container.innerHTML = list.map(v => {
        const thumbUrl = v.youtubeId ? `https://i.ytimg.com/vi/${v.youtubeId}/mqdefault.jpg` : '';
        return `
        <article class="video-card">
            <div>
                ${thumbUrl ? `
                    <button type="button" class="video-thumb-btn" onclick="openVideoModal('${v.youtubeId}', 'thumbnail')" aria-label="تشغيل فيديو: ${v.title}">
                        <img src="${thumbUrl}" alt="${v.title}" width="320" height="180" loading="lazy" decoding="async">
                        <span class="video-play-overlay" aria-hidden="true">▶</span>
                        ${v.duration ? `<span class="video-duration" dir="ltr">${v.duration}</span>` : ''}
                    </button>` : ''}
                <div class="vid-meta">
                    <span class="vid-cat">${v.categoryLabel}</span>
                    <span class="vid-status">${v.status}</span>
                </div>
                <h4 style="margin-top:0.42rem;">${v.title}</h4>
                <p class="vid-summary">${v.summary}</p>
            </div>
            <div style="display:flex;gap:0.6rem;flex-wrap:wrap;margin-top:0.35rem;">
                ${v.youtubeId
                    ? `<button type="button" class="btn btn-cyan" style="padding:0.48rem 0.95rem;font-size:0.83rem;flex:1;" onclick="openVideoModal('${v.youtubeId}', 'watch_button')">▶️ شاهد هنا</button>`
                    : `<a href="${v.youtubeUrl}" target="_blank" rel="noopener noreferrer" class="btn btn-gold" style="padding:0.48rem 0.95rem;font-size:0.83rem;flex:1;">🔔 قريباً — اشترك للتنبيه</a>`
                }
                ${v.guideUrl
                    ? `<a href="${v.guideUrl}" class="btn btn-gold" style="padding:0.48rem 0.85rem;font-size:0.81rem;" onclick="trackEvent('video_guide_click', { video_id: '${v.id}', guide_url: '${v.guideUrl}' })">${v.guideLabel || '📖 الدليل'}</a>`
                    : ''
                }
                <a href="${v.youtubeUrl}" target="_blank" rel="noopener noreferrer" class="btn btn-outline" style="padding:0.48rem 0.85rem;font-size:0.81rem;">يوتيوب ↗</a>
            </div>
        </article>`;
    }).join('');
}

/* 3. Render Smart Prompts Lab (With Interactive Idea Builder on Stage 1) */
function getPromptText(idx) {
    const p = DATA.prompts[idx];
    if (!p.isDynamic) return p.text;
    const input = document.getElementById('idea-input');
    const userIdea = input && input.value.trim() ? input.value.trim() : p.defaultIdea;
    return `${p.textBefore}${userIdea}${p.textAfter}`;
}

function renderPrompts() {
    const container = document.getElementById('prompts-container');
    container.innerHTML = DATA.prompts.map((p, idx) => `
        <div class="prompt-card" id="prompt-${idx + 1}">
            <div>
                <span class="prompt-step">${p.step}</span>
                <h4>${p.title}</h4>
                <div class="prompt-hint">${p.hint}</div>
                ${p.isDynamic ? `
                    <div class="idea-input-wrap">
                        <input type="text" id="idea-input" class="idea-input" placeholder="✍️ اكتب فكرتك هنا (مثلاً: أتمتة تقارير إكسل / فرز فواتير محل)..." oninput="updateDynamicPrompt()">
                    </div>` : ''
                }
                <div class="prompt-text" id="prompt-text-${idx}"></div>
            </div>
            <div class="prompt-actions">
                <button type="button" class="copy-btn" onclick="copyPrompt(${idx}, this)">
                    ${p.isDynamic ? '📋 نسخ الأمر الأول جاهزاً بفكرتك' : `📋 نسخ ${p.step}`}
                </button>
                <button type="button" class="copy-link-btn" onclick="copyPromptLink(${idx}, this)" aria-label="نسخ رابط مباشر للأمر ${idx + 1}">
                    🔗 نسخ رابط الأمر
                </button>
            </div>
        </div>
    `).join('');

    DATA.prompts.forEach((_, idx) => {
        document.getElementById(`prompt-text-${idx}`).textContent = getPromptText(idx);
    });
}

function updateDynamicPrompt() {
    const el = document.getElementById('prompt-text-0');
    if (el) el.textContent = getPromptText(0);
}

function trackEvent(eventName, params) {
    if (typeof window.gtag === 'function') {
        window.gtag('event', eventName, params || {});
    }
}

function copyTextSafe(text) {
    if (navigator.clipboard && window.isSecureContext) {
        return navigator.clipboard.writeText(text);
    }
    return new Promise((resolve, reject) => {
        const ta = document.createElement('textarea');
        ta.value = text;
        ta.setAttribute('readonly', '');
        ta.style.position = 'fixed';
        ta.style.opacity = '0';
        document.body.appendChild(ta);
        ta.select();
        try {
            document.execCommand('copy');
            resolve();
        } catch (err) {
            reject(err);
        } finally {
            ta.remove();
        }
    });
}

function copyPrompt(idx, btn) {
    const prompt = DATA.prompts[idx];
    const text = getPromptText(idx);
    copyTextSafe(text).then(() => {
        const prev = btn.textContent;
        btn.textContent = '✅ تم النسخ بنجاح!';
        btn.classList.add('copied');
        showToast(`✅ تم نسخ (${prompt.step}) — الصقه الآن في Gemini أو ChatGPT`);
        trackEvent('prompt_copy', {
            prompt_title: prompt.title,
            prompt_step: prompt.step,
            prompt_id: `prompt-${idx + 1}`
        });
        setTimeout(() => {
            btn.textContent = prev;
            btn.classList.remove('copied');
        }, 2200);
    });
}

function copyPromptLink(idx, btn) {
    const hash = `#prompt-${idx + 1}`;
    const url = `${window.location.origin}${window.location.pathname}${hash}`;
    copyTextSafe(url).then(() => {
        const prev = btn.textContent;
        btn.textContent = '✅ تم نسخ الرابط!';
        btn.classList.add('copied');
        showToast(`🔗 تم نسخ الرابط المباشر للأمر (${DATA.prompts[idx].step})`);
        setTimeout(() => {
            btn.textContent = prev;
            btn.classList.remove('copied');
        }, 2200);
    });
}

function handlePromptDeepLink() {
    const hash = window.location.hash;
    if (!/^#prompt-\d+$/.test(hash)) return;
    const target = document.getElementById(hash.slice(1));
    if (!target) return;
    const section = target.closest('.reveal');
    if (section) section.classList.add('visible');
    document.querySelectorAll('.prompt-card.prompt-highlight').forEach(el => el.classList.remove('prompt-highlight'));
    requestAnimationFrame(() => {
        target.scrollIntoView({ behavior: 'smooth', block: 'center' });
        target.classList.add('prompt-highlight');
        setTimeout(() => target.classList.remove('prompt-highlight'), 4500);
    });
}

/* 4. Render Filterable Projects Gallery (Real Photos + Auto CAD Blueprints, Zero 404s) */
let currentFilteredProjects = DATA.projects;
let projectsExpanded = false;
const INITIAL_PROJECTS_COUNT = 6;

function renderProjects(filter) {
    currentFilteredProjects = filter === 'all'
        ? DATA.projects
        : DATA.projects.filter(p => p.categories.includes(filter));

    const allTab = document.getElementById('projects-all-tab');
    if (allTab) allTab.textContent = `الكل (${DATA.projects.length})`;

    const showToggle = filter === 'all' && currentFilteredProjects.length > INITIAL_PROJECTS_COUNT;
    const toggleWrap = document.getElementById('toggle-projects-wrap');
    const toggleBtn = document.getElementById('toggle-projects-btn');
    if (toggleWrap) toggleWrap.style.display = showToggle ? '' : 'none';

    const container = document.getElementById('projects-container');
    container.classList.toggle('expanded', filter !== 'all' || projectsExpanded);
    container.innerHTML = currentFilteredProjects.map((p, idx) => {
        const isExtra = showToggle && idx >= INITIAL_PROJECTS_COUNT;
        if (p.image) loadedImages[p.id] = true;
        else loadedImages[p.id] = false;
        return `
        <article class="spotlight-card ${isExtra ? 'project-extra' : ''}">
            <button type="button" class="media-trigger" onclick="openLightbox('projects', ${idx})" aria-label="عرض تفاصيل ${p.title}">
                <div class="blueprint-stage">
                    ${getBlueprintSVG(p.blueprint)}
                    ${p.privacyNote ? `<span class="blueprint-note">${p.privacyNote}</span>` : ''}
                </div>
                ${p.image ? `<img src="${p.image}" alt="${p.title}" width="640" height="360" loading="lazy" decoding="async"
                     onload="loadedImages['${p.id}']=true"
                     onerror="loadedImages['${p.id}']=false; this.remove();">` : ''}
                <span class="zoom-hint">🔍 استعراض</span>
            </button>
            <div class="project-info">
                <span class="project-meta">${p.meta}</span>
                <h3>${p.title}</h3>
                <div class="project-submeta">${p.role} • ${p.org} (${p.period})</div>
                <p>${p.description}</p>
            </div>
        </article>`;
    }).join('');

    if (toggleBtn && showToggle) {
        const hiddenCount = currentFilteredProjects.length - INITIAL_PROJECTS_COUNT;
        toggleBtn.textContent = projectsExpanded
            ? 'إخفاء المشاريع الأقدم ⬆'
            : `عرض كامل المشاريع (${hiddenCount} مشاريع إضافية) ⬇`;
    }

    bindSpotlights();
}

function toggleProjects() {
    projectsExpanded = !projectsExpanded;
    const container = document.getElementById('projects-container');
    const toggleBtn = document.getElementById('toggle-projects-btn');
    container.classList.toggle('expanded', projectsExpanded);
    const hiddenCount = Math.max(0, currentFilteredProjects.length - INITIAL_PROJECTS_COUNT);
    toggleBtn.textContent = projectsExpanded
        ? 'إخفاء المشاريع الأقدم ⬆'
        : `عرض كامل المشاريع (${hiddenCount} مشاريع إضافية) ⬇`;
}

/* 5. Render Career Timeline */
function renderTimeline() {
    const tl = document.getElementById('career-timeline');
    tl.innerHTML = DATA.timeline.map(item => `
        <div class="timeline-item ${item.extra ? 'timeline-extra' : ''}">
            <span class="timeline-date">${item.date}</span>
            <h3>${item.title}</h3>
            <p>${item.desc}</p>
        </div>
    `).join('');
    document.getElementById('toggle-timeline-btn').textContent = `عرض كامل السجل المهني (${DATA.timeline.length} محطات) ⬇`;
}

function toggleTimeline() {
    const tl = document.getElementById('career-timeline');
    const btn = document.getElementById('toggle-timeline-btn');
    tl.classList.toggle('expanded');
    btn.textContent = tl.classList.contains('expanded')
        ? 'إخفاء المحطات الأقدم ⬆'
        : `عرض كامل السجل المهني (${DATA.timeline.length} محطات) ⬇`;
}

/* 6. Enhanced Lightbox (Prev/Next + Keyboard + Scroll Lock) */
function openLightbox(source, index) {
    activeLightboxItems = source === 'systems'
        ? DATA.systems.map(s => ({
            id: s.id, image: s.image, title: s.title,
            meta: `${s.tag} • ${s.subtitle}`, desc: s.description, blueprint: 'structural'
        }))
        : currentFilteredProjects.map(p => ({
            id: p.id, image: p.image, title: p.title,
            meta: `${p.role} | ${p.org} | ${p.period}`, desc: p.description,
            blueprint: p.blueprint, privacyNote: p.privacyNote
        }));

    activeLightboxIndex = index;
    renderLightboxSlide();
    document.getElementById('lightbox').classList.add('open');
    document.body.style.overflow = 'hidden';
}

function renderLightboxSlide() {
    const item = activeLightboxItems[activeLightboxIndex];
    const mediaBox = document.getElementById('lb-media');

    if (!item.image || loadedImages[item.id] === false) {
        mediaBox.innerHTML = `
            <div class="blueprint-stage">
                ${getBlueprintSVG(item.blueprint)}
                ${item.privacyNote ? `<span class="blueprint-note">${item.privacyNote}</span>` : ''}
            </div>`;
    } else {
        mediaBox.innerHTML = `<img src="${item.image}" alt="${item.title}" onerror="this.outerHTML='<div class=blueprint-stage>${getBlueprintSVG(item.blueprint).replace(/"/g, '&quot;')}</div>'">`;
    }

    document.getElementById('lb-counter').textContent = `${activeLightboxIndex + 1} / ${activeLightboxItems.length}`;
    document.getElementById('lb-title').textContent = item.title;
    document.getElementById('lb-meta').textContent = item.meta;
    document.getElementById('lb-desc').textContent = item.desc;
}

function stepLightbox(dir) {
    if (!activeLightboxItems.length) return;
    activeLightboxIndex = (activeLightboxIndex + dir + activeLightboxItems.length) % activeLightboxItems.length;
    renderLightboxSlide();
}

function closeLightbox() {
    document.getElementById('lightbox').classList.remove('open');
    document.body.style.overflow = '';
}

/* 7. Video Modal & Smart WhatsApp Wizard Modal */
function openVideoModal(ytId, trigger) {
    const video = DATA.videos.find(v => v.youtubeId === ytId);
    trackEvent('video_play', {
        video_id: video ? video.id : ytId,
        youtube_id: ytId,
        video_title: video ? video.title : ytId,
        video_category: video ? video.category : 'unknown',
        play_trigger: trigger || 'modal'
    });
    document.getElementById('yt-iframe').src = `https://www.youtube.com/embed/${ytId}?autoplay=1&rel=0`;
    document.getElementById('video-modal').classList.add('open');
    document.body.style.overflow = 'hidden';
}

function closeVideoModal() {
    document.getElementById('yt-iframe').src = '';
    document.getElementById('video-modal').classList.remove('open');
    document.body.style.overflow = '';
}

function openRequestModal(preselectedType) {
    const select = document.getElementById('req-type');
    if (preselectedType) {
        for (const opt of select.options) {
            if (opt.value === preselectedType) { select.value = preselectedType; break; }
        }
    }
    document.getElementById('request-modal').classList.add('open');
    document.body.style.overflow = 'hidden';
}

function closeRequestModal() {
    document.getElementById('request-modal').classList.remove('open');
    document.body.style.overflow = '';
}

/* Case Study & Privacy Modals */
function openCaseStudy(sysId) {
    const cs = CASE_STUDIES[sysId];
    if (!cs) return;
    document.getElementById('cs-badge').textContent = cs.badge;
    document.getElementById('cs-title').textContent = cs.title;
    document.getElementById('cs-subtitle').textContent = cs.subtitle;
    document.getElementById('cs-problem').textContent = cs.problem;
    document.getElementById('cs-solution').textContent = cs.solution;
    document.getElementById('cs-result').textContent = cs.result;
    document.getElementById('cs-cta-btn').onclick = () => {
        closeCaseStudy();
        openRequestModal(cs.requestType);
    };
    document.getElementById('case-study-modal').classList.add('open');
    document.body.style.overflow = 'hidden';
    trackEvent('case_study_open', { system_id: sysId });
}

function closeCaseStudy() {
    document.getElementById('case-study-modal').classList.remove('open');
    document.body.style.overflow = '';
}

function openPrivacyModal() {
    document.getElementById('privacy-modal').classList.add('open');
    document.body.style.overflow = 'hidden';
}

function closePrivacyModal() {
    document.getElementById('privacy-modal').classList.remove('open');
    document.body.style.overflow = '';
}

/* UTM / Traffic Source Attribution (stored for current session) */
function captureTrafficSource() {
    try {
        const params = new URLSearchParams(window.location.search);
        const utmSource = params.get('utm_source');
        const utmMedium = params.get('utm_medium');
        if (utmSource) {
            sessionStorage.setItem('nf_utm_source', utmSource.trim().slice(0, 60));
            if (utmMedium) sessionStorage.setItem('nf_utm_medium', utmMedium.trim().slice(0, 60));
        } else if (!sessionStorage.getItem('nf_utm_source') && document.referrer) {
            const refUrl = new URL(document.referrer);
            if (refUrl.hostname && refUrl.hostname !== window.location.hostname) {
                sessionStorage.setItem('nf_utm_source', refUrl.hostname.replace(/^www\./, ''));
            }
        }
    } catch (_) { /* ignore storage/URL errors */ }
}

function getTrafficSource() {
    try {
        return sessionStorage.getItem('nf_utm_source') || '';
    } catch (_) {
        return '';
    }
}

document.getElementById('request-form').addEventListener('submit', (e) => {
    e.preventDefault();
    const type = document.getElementById('req-type').value;
    const mode = document.getElementById('req-mode').value;
    const templates = document.getElementById('req-templates')?.value || '';
    const details = document.getElementById('req-details').value.trim();
    const source = getTrafficSource();

    let msg = `السلام عليكم م. لطفي (موقع نيو فيوتشر)\n`;
    msg += `🔹 نوع الطلب: ${type}\n`;
    msg += `🔹 نطاق التنفيذ: ${mode}\n`;
    if (templates) msg += `🔹 القوالب والملفات الحالية: ${templates}\n`;
    if (details) msg += `🔹 التفاصيل: ${details}\n`;
    if (source) msg += `🔹 المصدر: ${source}`;

    trackEvent('whatsapp_lead_click', {
        lead_source: 'request_wizard',
        service_type: type,
        execution_mode: mode,
        has_templates: templates,
        utm_source: source || 'direct'
    });
    window.open(`https://wa.me/${DATA.whatsappNumber}?text=${encodeURIComponent(msg.trim())}`, '_blank', 'noopener,noreferrer');
    closeRequestModal();
});

/* Modal backdrop clicks & Keyboard navigation */
document.getElementById('lightbox').addEventListener('click', closeLightbox);
document.getElementById('video-modal').addEventListener('click', closeVideoModal);
document.getElementById('request-modal').addEventListener('click', closeRequestModal);
document.getElementById('case-study-modal').addEventListener('click', closeCaseStudy);
document.getElementById('privacy-modal').addEventListener('click', closePrivacyModal);

document.addEventListener('keydown', (e) => {
    const lbOpen = document.getElementById('lightbox').classList.contains('open');
    if (e.key === 'Escape') {
        closeLightbox();
        closeVideoModal();
        closeRequestModal();
        closeCaseStudy();
        closePrivacyModal();
    } else if (lbOpen && e.key === 'ArrowLeft') {
        stepLightbox(1);
    } else if (lbOpen && e.key === 'ArrowRight') {
        stepLightbox(-1);
    }
});

/* 8. Tabs, Before/After Slider, ROI Calculator */
document.getElementById('video-tabs').addEventListener('click', (e) => {
    if (!e.target.classList.contains('tab-btn')) return;
    document.querySelectorAll('#video-tabs .tab-btn').forEach(b => b.classList.remove('active'));
    e.target.classList.add('active');
    renderVideos(e.target.dataset.filter);
});

document.getElementById('project-tabs').addEventListener('click', (e) => {
    if (!e.target.classList.contains('tab-btn')) return;
    document.querySelectorAll('#project-tabs .tab-btn').forEach(b => b.classList.remove('active'));
    e.target.classList.add('active');
    renderProjects(e.target.dataset.filter);
});

document.getElementById('compare-range').addEventListener('input', (e) => {
    document.getElementById('compare-stage').style.setProperty('--pos', e.target.value + '%');
});

const hoursInput = document.getElementById('roi-hours');
const daysInput = document.getElementById('roi-days');
function updateROI() {
    const h = parseFloat(hoursInput.value);
    const d = parseInt(daysInput.value, 10);
    const yearlyHours = Math.round(h * d * 12);
    const yearlyDays = Math.round(yearlyHours / 8);
    const savedHours = Math.round(yearlyHours * 0.9);

    document.getElementById('roi-hours-val').textContent = `${h} ساعة`;
    document.getElementById('roi-days-val').textContent = `${d} يوم`;
    document.getElementById('roi-yearly-hours').textContent = yearlyHours.toLocaleString('en-US');
    document.getElementById('roi-yearly-days').textContent = yearlyDays.toLocaleString('en-US');
    document.getElementById('roi-saved-hours').textContent = `${savedHours.toLocaleString('en-US')} ساعة`;

    const source = getTrafficSource();
    let waMsg = `السلام عليكم م. لطفي، حسبت في موقعك أنني أخسر نحو ${yearlyHours} ساعة سنوياً (${yearlyDays} يوم عمل) في الأعمال المتكررة، وأرغب في بناء نظام أتمتة مخصص لتوفير هذا الوقت.`;
    if (source) waMsg += `\n🔹 المصدر: ${source}`;
    document.getElementById('roi-wa-btn').href = `https://wa.me/${DATA.whatsappNumber}?text=${encodeURIComponent(waMsg)}`;
}
hoursInput.addEventListener('input', updateROI);
daysInput.addEventListener('input', updateROI);

/* 9. Battery-Smart Hero Canvas (Pauses offscreen & respects reduced-motion) */
(function initCanvas() {
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    const canvas = document.getElementById('hero-canvas');
    const heroEl = document.querySelector('.hero');
    const ctx = canvas.getContext('2d');
    let w, h, nodes = [], isVisible = true, rafId = null;
    const mouse = { x: -999, y: -999 };
    const count = window.innerWidth < 768 ? 24 : 46;

    function resize() {
        w = canvas.width = canvas.offsetWidth;
        h = canvas.height = canvas.offsetHeight;
    }
    window.addEventListener('resize', resize);
    resize();

    for (let i = 0; i < count; i++) {
        nodes.push({
            x: Math.random() * w, y: Math.random() * h,
            vx: (Math.random() - 0.5) * 0.42, vy: (Math.random() - 0.5) * 0.42,
            r: Math.random() * 2 + 1.2, gold: i % 4 === 0
        });
    }

    heroEl.addEventListener('mousemove', (e) => {
        const rect = canvas.getBoundingClientRect();
        mouse.x = e.clientX - rect.left;
        mouse.y = e.clientY - rect.top;
    });

    function draw() {
        if (!isVisible) { rafId = null; return; }
        ctx.clearRect(0, 0, w, h);
        for (let i = 0; i < nodes.length; i++) {
            const n = nodes[i];
            n.x += n.vx; n.y += n.vy;
            if (n.x < 0 || n.x > w) n.vx *= -1;
            if (n.y < 0 || n.y > h) n.vy *= -1;

            ctx.beginPath();
            ctx.arc(n.x, n.y, n.r, 0, Math.PI * 2);
            ctx.fillStyle = n.gold ? 'rgba(229, 184, 66, 0.7)' : 'rgba(0, 229, 255, 0.65)';
            ctx.fill();

            for (let j = i + 1; j < nodes.length; j++) {
                const m = nodes[j];
                const dist = Math.hypot(n.x - m.x, n.y - m.y);
                if (dist < 130) {
                    ctx.beginPath();
                    ctx.moveTo(n.x, n.y);
                    ctx.lineTo(m.x, m.y);
                    ctx.strokeStyle = `rgba(0, 229, 255, ${(1 - dist / 130) * 0.15})`;
                    ctx.stroke();
                }
            }

            const mDist = Math.hypot(n.x - mouse.x, n.y - mouse.y);
            if (mDist < 155) {
                ctx.beginPath();
                ctx.moveTo(n.x, n.y);
                ctx.lineTo(mouse.x, mouse.y);
                ctx.strokeStyle = `rgba(229, 184, 66, ${(1 - mDist / 155) * 0.3})`;
                ctx.stroke();
            }
        }
        rafId = requestAnimationFrame(draw);
    }

    new IntersectionObserver((entries) => {
        isVisible = entries[0].isIntersecting;
        if (isVisible && !rafId) draw();
    }).observe(heroEl);

    draw();
})();

/* 10. Active Nav Highlight, Scroll Reveal, Counters, Spotlights & Mobile Menu */
function bindSpotlights() {
    document.querySelectorAll('.spotlight-card').forEach(card => {
        if (card.dataset.spotBound) return;
        card.dataset.spotBound = '1';
        card.addEventListener('mousemove', (e) => {
            const rect = card.getBoundingClientRect();
            card.style.setProperty('--mx', (e.clientX - rect.left) + 'px');
            card.style.setProperty('--my', (e.clientY - rect.top) + 'px');
        });
    });
}

const menuToggle = document.getElementById('menu-toggle');
const mainNav = document.getElementById('main-nav');
menuToggle.addEventListener('click', () => {
    const isOpen = mainNav.classList.toggle('open');
    menuToggle.setAttribute('aria-expanded', String(isOpen));
});
mainNav.querySelectorAll('a, button').forEach(el => {
    el.addEventListener('click', () => {
        mainNav.classList.remove('open');
        menuToggle.setAttribute('aria-expanded', 'false');
    });
});

window.addEventListener('scroll', () => {
    const st = document.documentElement.scrollTop;
    const sh = document.documentElement.scrollHeight - document.documentElement.clientHeight;
    document.getElementById('scroll-progress').style.width = (sh > 0 ? (st / sh) * 100 : 0) + '%';
    document.getElementById('main-header').classList.toggle('scrolled', st > 35);
});

const sectionLinks = [...document.querySelectorAll('#main-nav a[href^="#"]')];
const spyObserver = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
        if (entry.isIntersecting) {
            const id = entry.target.id;
            sectionLinks.forEach(a => a.classList.toggle('active', a.getAttribute('href') === `#${id}`));
        }
    });
}, { rootMargin: '-35% 0px -55% 0px' });
document.querySelectorAll('section[id]').forEach(sec => spyObserver.observe(sec));

const revealObserver = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
        if (entry.isIntersecting) {
            entry.target.classList.add('visible');
            revealObserver.unobserve(entry.target);
        }
    });
}, { threshold: 0.08 });
document.querySelectorAll('.reveal').forEach(el => revealObserver.observe(el));

let countersRan = false;
const statsBarEl = document.querySelector('.stats-bar');
if (statsBarEl && !window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
    new IntersectionObserver((entries, observer) => {
        if (entries[0].isIntersecting && !countersRan) {
            countersRan = true;
            observer.disconnect();
            const DURATION = 600;
            const startTime = performance.now();
            document.querySelectorAll('.counter').forEach(el => {
                const target = Number(el.dataset.target);
                if (!Number.isFinite(target) || target <= 0) return;
                const prefix = el.dataset.prefix || '';
                const suffix = el.dataset.suffix || '';
                const finalText = `${prefix}${target}${suffix}`;
                el.setAttribute('aria-label', finalText);

                let finished = false;
                const finalize = () => {
                    if (finished) return;
                    finished = true;
                    el.textContent = finalText;
                };

                function tick(now) {
                    if (finished) return;
                    const progress = Math.min(1, (now - startTime) / DURATION);
                    const eased = 1 - Math.pow(1 - progress, 3);
                    const val = Math.round(target * eased);
                    el.textContent = `${prefix}${val}${suffix}`;
                    if (progress < 1) {
                        requestAnimationFrame(tick);
                    } else {
                        finalize();
                    }
                }

                requestAnimationFrame(tick);
                setTimeout(finalize, DURATION + 120);
            });
        }
    }, { threshold: 0.35 }).observe(statsBarEl);
}

function showToast(msg) {
    const t = document.getElementById('toast');
    t.textContent = msg;
    t.classList.add('show');
    setTimeout(() => t.classList.remove('show'), 2800);
}

/* 11. Lightweight GA4 Outbound & Lead Conversion Tracking */
(function initAnalyticsEvents() {
    document.addEventListener('click', (e) => {
        const link = e.target.closest('a[href]');
        if (!link) return;
        const href = link.getAttribute('href') || '';
        const lower = href.toLowerCase();

        if (lower.includes('wa.me/967773725655')) {
            trackEvent('whatsapp_lead_click', {
                lead_source: link.id || link.closest('section')?.id || 'site_link',
                link_url: href,
                utm_source: getTrafficSource() || 'direct'
            });
            return;
        }

        let platform = '';
        if (lower.includes('youtube.com') || lower.includes('youtu.be')) platform = 'youtube';
        else if (lower.includes('t.me/') || lower.includes('telegram.me')) platform = 'telegram';
        else if (lower.includes('facebook.com')) platform = 'facebook';
        else if (lower.includes('instagram.com')) platform = 'instagram';
        else if (lower.includes('tiktok.com')) platform = 'tiktok';
        else if (lower.includes('whatsapp.com/channel')) platform = 'whatsapp_channel';

        if (platform) {
            trackEvent('social_outbound_click', {
                platform: platform,
                link_url: href
            });
        }
    });
})();

/* 12. Smart PWA Install Button & Offline-Ready Service Worker */
(function initPWA() {
    let deferredPrompt = null;
    const installBtn = document.getElementById('install-app-btn');

    window.addEventListener('beforeinstallprompt', (e) => {
        e.preventDefault();
        deferredPrompt = e;
        if (installBtn) installBtn.classList.add('available');
    });

    if (installBtn) {
        installBtn.addEventListener('click', () => {
            if (!deferredPrompt) return;
            deferredPrompt.prompt();
            trackEvent('pwa_install_click', { utm_source: getTrafficSource() || 'direct' });
            deferredPrompt.userChoice.finally(() => {
                deferredPrompt = null;
                installBtn.classList.remove('available');
            });
        });
    }

    window.addEventListener('appinstalled', () => {
        if (installBtn) installBtn.classList.remove('available');
        trackEvent('pwa_installed', {});
    });

    if ('serviceWorker' in navigator && (location.protocol === 'https:' || location.hostname === 'localhost')) {
        window.addEventListener('load', () => {
            navigator.serviceWorker.register('sw.js').catch(() => {});
        });
    }
})();

window.addEventListener('hashchange', handlePromptDeepLink);

/* Init All */
captureTrafficSource();
renderSystems();
renderVideos('all');
renderPrompts();
renderProjects('all');
renderTimeline();
updateROI();
bindSpotlights();
handlePromptDeepLink();