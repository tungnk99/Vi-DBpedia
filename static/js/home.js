// home.js - Animation & Interactions cho Trang chủ

document.addEventListener('DOMContentLoaded', () => {
  // 0. Smart search suggestions from real dataset
  const searchInput = document.getElementById('hero-search-input');
  const autoList = document.getElementById('autocomplete-list');
  let suggestTimer = null;
  let latestQuery = "";

  const hideAutoList = () => {
    if (autoList) autoList.innerHTML = "";
  };

  const renderSuggestions = (items) => {
    if (!autoList) return;
    if (!items || !items.length) {
      autoList.innerHTML = "";
      return;
    }
    autoList.innerHTML = items.map((s) => (
      `<a class="autocomplete-item" href="/search?q=${encodeURIComponent(s)}">🔎 ${s}</a>`
    )).join("");
  };

  const fetchSuggestions = async (q) => {
    const params = new URLSearchParams({ q, limit: "8" });
    const res = await fetch(`/search/suggest?${params.toString()}`);
    if (!res.ok) return [];
    const data = await res.json();
    return data.suggestions || [];
  };

  if (searchInput && autoList) {
    searchInput.addEventListener('input', () => {
      const q = (searchInput.value || "").trim();
      latestQuery = q;
      clearTimeout(suggestTimer);
      if (!q) {
        hideAutoList();
        return;
      }
      suggestTimer = setTimeout(async () => {
        try {
          const suggestions = await fetchSuggestions(q);
          if (latestQuery !== q) return;
          renderSuggestions(suggestions);
        } catch {
          hideAutoList();
        }
      }, 180);
    });

    searchInput.addEventListener('blur', () => {
      setTimeout(hideAutoList, 180);
    });

    searchInput.addEventListener('focus', () => {
      if ((searchInput.value || "").trim()) {
        searchInput.dispatchEvent(new Event('input'));
      }
    });
  }
  
  // Stats: số đã render từ server (Jinja) — không dùng IntersectionObserver (dễ bị kẹt ở 0).

  // 2. RDF Graph Animation Canvas
  const canvas = document.getElementById('rdf-canvas');
  if (canvas) {
    const ctx = canvas.getContext('2d');
    let width = canvas.width = 500;
    let height = canvas.height = 500;

    const nodes = [];
    const numNodes = 15;
    const colors = ['#3b82f6', '#8b5cf6', '#f43f5e', '#10b981', '#f59e0b'];

    for (let i = 0; i < numNodes; i++) {
      nodes.push({
        x: Math.random() * width,
        y: Math.random() * height,
        vx: (Math.random() - 0.5) * 1,
        vy: (Math.random() - 0.5) * 1,
        radius: Math.random() * 4 + 2,
        color: colors[Math.floor(Math.random() * colors.length)]
      });
    }

    function drawGraph() {
      ctx.clearRect(0, 0, width, height);
      
      // Draw edges
      for (let i = 0; i < nodes.length; i++) {
        for (let j = i + 1; j < nodes.length; j++) {
          const dx = nodes[i].x - nodes[j].x;
          const dy = nodes[i].y - nodes[j].y;
          const dist = Math.sqrt(dx * dx + dy * dy);
          
          if (dist < 150) {
            ctx.beginPath();
            ctx.moveTo(nodes[i].x, nodes[i].y);
            ctx.lineTo(nodes[j].x, nodes[j].y);
            ctx.strokeStyle = `rgba(255, 255, 255, ${1 - dist/150})`;
            ctx.lineWidth = 1;
            ctx.stroke();
            
            // Text cho 1 số edge
            if (Math.random() > 0.95) {
               ctx.fillStyle = `rgba(148, 163, 184, ${1 - dist/150})`;
               ctx.font = '10px monospace';
               ctx.fillText('rdf:type', (nodes[i].x + nodes[j].x)/2, (nodes[i].y + nodes[j].y)/2);
            }
          }
        }
      }

      // Draw nodes
      for (let i = 0; i < nodes.length; i++) {
        const node = nodes[i];
        
        node.x += node.vx;
        node.y += node.vy;
        
        if (node.x < 0 || node.x > width) node.vx *= -1;
        if (node.y < 0 || node.y > height) node.vy *= -1;
        
        ctx.beginPath();
        ctx.arc(node.x, node.y, node.radius, 0, Math.PI * 2);
        ctx.fillStyle = node.color;
        ctx.fill();
        
        // Glow
        ctx.shadowBlur = 10;
        ctx.shadowColor = node.color;
        ctx.fill();
        ctx.shadowBlur = 0;
      }

      requestAnimationFrame(drawGraph);
    }
    
    drawGraph();
  }
});
