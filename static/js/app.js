(function () {
    "use strict";

    let map;
    let markers = [];
    let allPubs = [];
    let userLocationMarker = null;
    let currentPub = null;
    let moveEndTimer = null;
    let searchTimer = null;

    function debounce(fn, ms) {
        let timer;
        return function (...args) {
            clearTimeout(timer);
            timer = setTimeout(() => fn.apply(this, args), ms);
        };
    }

    // Toast
    function showToast(msg) {
        const el = document.getElementById("toast");
        el.textContent = msg;
        el.classList.add("show");
        setTimeout(() => el.classList.remove("show"), 2500);
    }

    // Loading
    function showLoading() {
        document.getElementById("loading-overlay").classList.remove("hidden");
    }

    function hideLoading() {
        document.getElementById("loading-overlay").classList.add("hidden");
    }

    // Map
    function initMap() {
        map = L.map("map", {
            center: MAP_CONFIG.center,
            zoom: MAP_CONFIG.zoom,
            zoomControl: false,
        });

        L.control.zoom({ position: "bottomright" }).addTo(map);

        L.tileLayer(MAP_CONFIG.tileUrl, {
            attribution: MAP_CONFIG.tileAttribution,
            maxZoom: MAP_CONFIG.maxZoom,
        }).addTo(map);

        map.on("moveend", debounce(function () {
            const fandom = document.getElementById("fandom-filter").value;
            const audio = document.getElementById("audio-filter").value;
            fetchPubs(fandom, audio);
        }, 500));

        map.on("click", function () {
            closeBottomSheet();
            history.pushState(null, "", "/");
        });
    }

    // Markers
    function clearMarkers() {
        markers.forEach(function (m) { map.removeLayer(m); });
        markers = [];
    }

    function renderMarkers(pubs) {
        clearMarkers();
        pubs.forEach(function (pub) {
            const team = KBO_TEAMS[pub.static_spec.main_fandom] || KBO_TEAMS["Neutral"];
            const marker = L.circleMarker([pub.location.lat, pub.location.lng], {
                radius: 10,
                fillColor: team.primary,
                fillOpacity: 0.9,
                color: "#FFFFFF",
                weight: 2,
            }).addTo(map);
            marker.on("click", function () { showPubDetail(pub); });
            markers.push(marker);
        });
    }

    // Fetch
    async function fetchPubs(fandom, audio) {
        fandom = fandom || "";
        audio = audio || "";
        showLoading();
        const params = new URLSearchParams();
        if (fandom) params.set("fandom", fandom);
        if (audio) params.set("audio", audio);
        const bounds = map.getBounds();
        if (bounds) {
            const sw = bounds.getSouthWest();
            const ne = bounds.getNorthEast();
            params.set("sw_lat", sw.lat);
            params.set("sw_lng", sw.lng);
            params.set("ne_lat", ne.lat);
            params.set("ne_lng", ne.lng);
        }
        const url = "/api/pubs" + (params.toString() ? "?" + params : "");
        try {
            const res = await fetch(url);
            if (!res.ok) throw new Error("HTTP " + res.status);
            const pubs = await res.json();
            allPubs = pubs;
            renderMarkers(pubs);
            document.getElementById("empty-state").classList.toggle("hidden", pubs.length > 0);
        } catch (err) {
            console.error("[fetchPubs]", err);
            showToast("데이터를 불러올 수 없습니다. 잠시 후 다시 시도해주세요.");
        } finally {
            hideLoading();
        }
    }

    // Pub detail
    function showPubDetail(pub) {
        currentPub = pub;
        const team = KBO_TEAMS[pub.static_spec.main_fandom] || KBO_TEAMS["Neutral"];

        document.getElementById("detail-name").textContent = pub.name;

        const badge = document.getElementById("detail-fandom-badge");
        badge.textContent = team.name_kr;
        badge.style.backgroundColor = team.primary;
        badge.style.color = "#FFFFFF";

        document.getElementById("detail-screen").textContent = pub.static_spec.screen_quality || "-";

        const audioEl = document.getElementById("detail-audio");
        const audioInfo = AUDIO_MAP[pub.static_spec.audio_status] || AUDIO_MAP.UNKNOWN;
        audioEl.innerHTML = '<span class="audio-dot" style="background:' + audioInfo.color + '"></span> ' + audioInfo.text;

        document.getElementById("detail-reservation").textContent = pub.static_spec.reservation_policy || "-";
        document.getElementById("detail-summary").textContent = pub.ai_summary || "";

        const sourcesEl = document.getElementById("detail-sources");
        if (pub.source_evidence && pub.source_evidence.length) {
            sourcesEl.innerHTML = pub.source_evidence.map(function (s) {
                return '<span class="source-tag">' + escapeHtml(s) + '</span>';
            }).join("");
        } else {
            sourcesEl.innerHTML = "";
        }

        document.getElementById("pub-detail").classList.remove("hidden");
        history.pushState({ pubId: pub.pub_id }, "", "/pub/" + pub.pub_id);
    }

    function closeBottomSheet() {
        document.getElementById("pub-detail").classList.add("hidden");
        currentPub = null;
    }

    function escapeHtml(str) {
        const d = document.createElement("div");
        d.textContent = str;
        return d.innerHTML;
    }

    // Search
    function initSearch() {
        const toggleBtn = document.getElementById("search-toggle");
        const panel = document.getElementById("search-panel");
        const input = document.getElementById("search-input");
        const clearBtn = document.getElementById("search-clear");
        const resultsList = document.getElementById("search-results");

        toggleBtn.addEventListener("click", function () {
            const isHidden = panel.classList.toggle("hidden");
            if (!isHidden) {
                input.focus();
            } else {
                input.value = "";
                resultsList.innerHTML = "";
            }
        });

        clearBtn.addEventListener("click", function () {
            input.value = "";
            resultsList.innerHTML = "";
            clearBtn.classList.remove("visible");
            input.focus();
        });

        const debouncedSearch = debounce(async function () {
            const q = input.value.trim();
            if (!q) {
                resultsList.innerHTML = "";
                return;
            }
            try {
                const res = await fetch("/api/pubs/search?q=" + encodeURIComponent(q));
                if (!res.ok) throw new Error("HTTP " + res.status);
                const results = await res.json();
                resultsList.innerHTML = "";
                results.slice(0, 10).forEach(function (pub) {
                    const li = document.createElement("li");
                    li.className = "search-result-item";
                    const team = KBO_TEAMS[pub.static_spec.main_fandom] || KBO_TEAMS["Neutral"];
                    li.innerHTML = '<span class="search-result-name">' + escapeHtml(pub.name) + '</span>' +
                        '<span class="fandom-badge" style="background:' + team.primary + ';color:#fff;font-size:0.7rem;padding:2px 6px;border-radius:4px;margin-left:6px;">' + escapeHtml(team.name_kr) + '</span>';
                    li.addEventListener("click", function () {
                        map.setView([pub.location.lat, pub.location.lng], 15);
                        showPubDetail(pub);
                        panel.classList.add("hidden");
                        input.value = "";
                        resultsList.innerHTML = "";
                    });
                    resultsList.appendChild(li);
                });
            } catch (err) {
                console.error("[search]", err);
            }
        }, 300);

        input.addEventListener("input", function () {
            clearBtn.classList.toggle("visible", input.value.length > 0);
            debouncedSearch();
        });

        document.addEventListener("keydown", function (e) {
            if (e.key === "Escape" && !panel.classList.contains("hidden")) {
                panel.classList.add("hidden");
                input.value = "";
                resultsList.innerHTML = "";
            }
        });
    }

    // Filters
    function initFilters() {
        const toggleBtn = document.getElementById("filter-toggle");
        const panel = document.getElementById("filter-panel");
        const fandomSelect = document.getElementById("fandom-filter");
        const audioSelect = document.getElementById("audio-filter");
        const resetBtn = document.getElementById("filter-reset");

        Object.entries(KBO_TEAMS).forEach(function ([key, val]) {
            if (key === "Neutral") return;
            const option = document.createElement("option");
            option.value = key;
            option.textContent = val.name_kr;
            fandomSelect.appendChild(option);
        });

        toggleBtn.addEventListener("click", function () {
            panel.classList.toggle("hidden");
        });

        function onFilterChange() {
            closeBottomSheet();
            fetchPubs(fandomSelect.value, audioSelect.value);
        }

        fandomSelect.addEventListener("change", onFilterChange);
        audioSelect.addEventListener("change", onFilterChange);

        resetBtn.addEventListener("click", function () {
            fandomSelect.value = "";
            audioSelect.value = "";
            closeBottomSheet();
            fetchPubs();
        });

        var emptyReset = document.getElementById("empty-reset");
        if (emptyReset) {
            emptyReset.addEventListener("click", function () {
                fandomSelect.value = "";
                audioSelect.value = "";
                fetchPubs();
            });
        }
    }

    // Geolocation
    function initLocate() {
        document.getElementById("locate-btn").addEventListener("click", function () {
            if (!navigator.geolocation) {
                showToast("위치 정보를 가져올 수 없습니다");
                return;
            }
            navigator.geolocation.getCurrentPosition(
                function (pos) {
                    const lat = pos.coords.latitude;
                    const lng = pos.coords.longitude;
                    map.setView([lat, lng], 14);
                    if (userLocationMarker) {
                        map.removeLayer(userLocationMarker);
                    }
                    userLocationMarker = L.circleMarker([lat, lng], {
                        radius: 8,
                        fillColor: "#3B82F6",
                        fillOpacity: 1,
                        color: "#FFFFFF",
                        weight: 3,
                    }).addTo(map);
                },
                function () {
                    showToast("위치 정보를 가져올 수 없습니다");
                }
            );
        });
    }

    // List view
    function initListView() {
        var listView = document.getElementById("list-view");
        var pubList = document.getElementById("pub-list");
        var listCount = document.getElementById("list-count");

        document.getElementById("list-toggle").addEventListener("click", function () {
            listView.classList.remove("hidden");
            renderList();
        });

        document.getElementById("list-close").addEventListener("click", function () {
            listView.classList.add("hidden");
        });

        function renderList() {
            listCount.textContent = allPubs.length + "개";
            pubList.innerHTML = "";
            allPubs.forEach(function (pub) {
                var li = document.createElement("li");
                li.className = "pub-card";
                var team = KBO_TEAMS[pub.static_spec.main_fandom] || KBO_TEAMS["Neutral"];
                var audioInfo = AUDIO_MAP[pub.static_spec.audio_status] || AUDIO_MAP.UNKNOWN;
                var summary = pub.ai_summary || "";
                li.innerHTML =
                    '<div class="pub-card-header">' +
                        '<span class="pub-card-name">' + escapeHtml(pub.name) + '</span>' +
                        '<span class="fandom-badge" style="background:' + team.primary + ';color:#fff;">' + escapeHtml(team.name_kr) + '</span>' +
                    '</div>' +
                    '<div class="pub-card-specs">' +
                        '<span>' + escapeHtml(pub.static_spec.screen_quality || "-") + '</span>' +
                        '<span><span class="audio-dot" style="background:' + audioInfo.color + '"></span> ' + audioInfo.text + '</span>' +
                    '</div>' +
                    '<p class="pub-card-summary">' + escapeHtml(summary) + '</p>';
                li.addEventListener("click", function () {
                    listView.classList.add("hidden");
                    map.setView([pub.location.lat, pub.location.lng], 15);
                    showPubDetail(pub);
                });
                pubList.appendChild(li);
            });
        }
    }

    // Share
    function initShare() {
        document.getElementById("share-btn").addEventListener("click", function () {
            if (!currentPub) return;
            var shareUrl = location.origin + "/pub/" + currentPub.pub_id;
            if (navigator.share) {
                navigator.share({ title: currentPub.name, url: shareUrl }).catch(function () {});
            } else if (navigator.clipboard && navigator.clipboard.writeText) {
                navigator.clipboard.writeText(shareUrl).then(function () {
                    showToast("링크가 복사되었습니다");
                }).catch(function () {
                    showToast("링크가 복사되었습니다");
                });
            } else {
                showToast("링크가 복사되었습니다");
            }
        });
    }

    // Report
    function initReport() {
        var modal = document.getElementById("report-modal");
        var textarea = document.getElementById("report-text");

        document.getElementById("report-btn").addEventListener("click", function () {
            if (!currentPub) return;
            textarea.value = "";
            modal.classList.remove("hidden");
        });

        document.getElementById("report-cancel").addEventListener("click", function () {
            modal.classList.add("hidden");
        });

        document.getElementById("report-submit").addEventListener("click", async function () {
            if (!currentPub) return;
            var message = textarea.value.trim();
            if (!message) return;
            try {
                var res = await fetch("/api/reports", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ pub_id: currentPub.pub_id, message: message }),
                });
                if (!res.ok) throw new Error("HTTP " + res.status);
                showToast("수정 요청이 접수되었습니다. 감사합니다.");
                modal.classList.add("hidden");
            } catch (err) {
                console.error("[report]", err);
                showToast("제보에 실패했습니다. 잠시 후 다시 시도해주세요.");
            }
        });
    }

    // Claim
    function initClaim() {
        var modal = document.getElementById("claim-modal");

        document.getElementById("claim-btn").addEventListener("click", function () {
            if (!currentPub) return;
            document.getElementById("claim-name").value = "";
            document.getElementById("claim-phone").value = "";
            document.getElementById("claim-email").value = "";
            document.getElementById("claim-message").value = "";
            modal.classList.remove("hidden");
        });

        document.getElementById("claim-cancel").addEventListener("click", function () {
            modal.classList.add("hidden");
        });

        document.getElementById("claim-submit").addEventListener("click", async function () {
            if (!currentPub) return;
            var name = document.getElementById("claim-name").value.trim();
            var phone = document.getElementById("claim-phone").value.trim();
            if (!name || !phone) {
                showToast("대표자명과 연락처를 입력해주세요.");
                return;
            }
            try {
                var res = await fetch("/api/claims", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({
                        pub_id: currentPub.pub_id,
                        owner_name: name,
                        phone: phone,
                        email: document.getElementById("claim-email").value.trim(),
                        message: document.getElementById("claim-message").value.trim(),
                    }),
                });
                if (!res.ok) throw new Error("HTTP " + res.status);
                showToast("주인 인증 신청이 접수되었습니다. 확인 후 연락드리겠습니다.");
                modal.classList.add("hidden");
            } catch (err) {
                console.error("[claim]", err);
                showToast("신청에 실패했습니다. 잠시 후 다시 시도해주세요.");
            }
        });
    }

    // URL routing
    async function checkUrlRoute() {
        var match = location.pathname.match(/^\/pub\/([^/]+)$/);
        if (!match) return;
        var pubId = match[1];
        try {
            var res = await fetch("/api/pubs/" + encodeURIComponent(pubId));
            if (!res.ok) throw new Error("HTTP " + res.status);
            var pub = await res.json();
            map.setView([pub.location.lat, pub.location.lng], 15);
            showPubDetail(pub);
        } catch (err) {
            console.error("[routing]", err);
        }
    }

    // Popstate
    window.addEventListener("popstate", function () {
        closeBottomSheet();
        document.getElementById("list-view").classList.add("hidden");
    });

    // Offline
    window.addEventListener("offline", function () {
        showToast("인터넷 연결이 끊어졌습니다");
    });

    // Init
    document.addEventListener("DOMContentLoaded", function () {
        initMap();
        initSearch();
        initFilters();
        initLocate();
        initListView();
        initShare();
        initReport();
        initClaim();
        fetchPubs();
        checkUrlRoute();
    });
})();
