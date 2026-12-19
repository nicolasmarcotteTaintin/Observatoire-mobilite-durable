(() => {
  const data = window.OBS_VELO_DATA;
  const uiConfig = window.OBS_VELO_UI || {};
  const number = new Intl.NumberFormat("fr-CA");
  const oneDecimal = new Intl.NumberFormat("fr-CA", {
    maximumFractionDigits: 1,
  });
  const fixedOneDecimal = new Intl.NumberFormat("fr-CA", {
    minimumFractionDigits: 1,
    maximumFractionDigits: 1,
  });
  const dateTime = new Intl.DateTimeFormat("fr-CA", {
    dateStyle: "medium",
    timeStyle: "short",
    timeZone: "America/Toronto",
  });
  const dayMonth = new Intl.DateTimeFormat("fr-CA", {
    day: "numeric",
    month: "long",
    timeZone: "UTC",
  });

  const $ = (selector) => document.querySelector(selector);

  if (!data) {
    document.body.classList.add("data-missing");
    return;
  }

  function applyUiDataOverrides() {
    const animationOverrides = uiConfig.animations || {};
    if (data.animations && Object.keys(animationOverrides).length) {
      data.animations = data.animations.map((animation) => ({
        ...animation,
        ...(animationOverrides[animation.id] || {}),
      }));
    }

    const stationNetworkOverrides = uiConfig.stationNetworks || {};
    if (data.stationNetworks && Object.keys(stationNetworkOverrides).length) {
      data.stationNetworks = data.stationNetworks.map((network) => ({
        ...network,
        ...(stationNetworkOverrides[network.id] || {}),
      }));
    }
  }

  function applyUiPresentationOverrides() {
    Object.entries(uiConfig.text || {}).forEach(([id, value]) => {
      setText(id, value);
    });

    Object.entries(uiConfig.cssVariables || {}).forEach(([name, value]) => {
      const variableName = name.startsWith("--") ? name : `--${name}`;
      document.documentElement.style.setProperty(variableName, value);
    });

    (uiConfig.bodyClasses || []).forEach((className) => {
      document.body.classList.add(className);
    });
  }

  function setText(id, value) {
    const element = document.getElementById(id);
    if (element) {
      element.textContent = value;
    }
  }

  function formatTrips(value) {
    return number.format(Math.round(value));
  }

  function formatCompact(value) {
    const absolute = Math.abs(value);
    if (absolute >= 1000000) {
      return `${fixedOneDecimal.format(value / 1000000)} M`;
    }
    if (absolute >= 1000) {
      return `${fixedOneDecimal.format(value / 1000)} k`;
    }
    return number.format(Math.round(value));
  }

  function formatShortTrips(value) {
    return `${oneDecimal.format(value / 1000000)} M`;
  }

  function formatDecimal(value) {
    return oneDecimal.format(value);
  }

  function formatHour(hour) {
    if (hour === null || hour === undefined) {
      return "--";
    }
    return `${String(hour).padStart(2, "0")} h`;
  }

  function escapeHtml(value) {
    return String(value)
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;")
      .replaceAll("'", "&#039;");
  }

  function initOverview() {
    const totalTrips = data.annualTrips.reduce((sum, row) => sum + row.trips, 0);
    const partialYear = data.annualTrips.find((row) => row.partial);
    const topCoverage = [...data.coverage].sort(
      (a, b) => b.stationsPer10k - a.stationsPer10k,
    )[0];

    setText("totalTrips", formatTrips(totalTrips));
    setText(
      "totalTripsNote",
      partialYear
        ? `${partialYear.year} partielle: ${formatTrips(partialYear.trips)} trajets`
        : "2022-2026",
    );
    setText("stationCount", formatTrips(data.stationSummary.stationsInstalled));
    setText(
      "stationCountNote",
      `${formatTrips(data.stationSummary.totalCapacity)} points d'ancrage`,
    );
    setText("bikeCount", formatTrips(data.stationSummary.bikesAvailable));
    setText(
      "bikeCountNote",
      `${formatTrips(data.stationSummary.ebikesAvailable)} électriques`,
    );
    setText("topBorough", topCoverage.arrondissement);
    setText(
      "topBoroughNote",
      `${formatDecimal(topCoverage.stationsPer10k)} stations / 10 000 hab.`,
    );
    setText(
      "stationUpdated",
      `Mis à jour le ${dateTime.format(new Date(data.stationSummary.statusUpdatedUtc))}`,
    );
    setText(
      "generatedAt",
      `Données préparées le ${dateTime.format(new Date(data.generatedAt))}`,
    );
    renderSourceReferences();
  }

  function renderSourceReferences() {
    const element = document.getElementById("sourceReferences");
    if (!element) {
      return;
    }
    if (document.body.dataset.page === "automobile") {
      element.textContent = "Sources: SAAQ accidents 2012-2022; SAAQ véhicules en circulation; cardata.wiki.";
      return;
    }
    const sources = data.sourceAttribution || [];
    if (!sources.length) {
      element.textContent = "Sources: BIXI données ouvertes et GBFS; àVélo GBFS; Ville de Montréal.";
      return;
    }

    element.textContent = "Sources: ";
    sources.forEach((source, index) => {
      if (index > 0) {
        element.append(document.createTextNode("; "));
      }
      const link = document.createElement("a");
      link.href = source.url;
      link.target = "_blank";
      link.rel = "noreferrer";
      link.textContent = source.label;
      element.append(link);
    });
  }

  function initNavigation() {
    document.querySelectorAll(".nav-menu").forEach((menu) => {
      menu.querySelectorAll("a").forEach((link) => {
        link.addEventListener("click", () => {
          menu.open = false;
        });
      });
    });
  }

  function initStationMap() {
    const svg = $("#stationMap");
    if (!svg) {
      return;
    }
    const networkControls = $("#stationNetworkControls");
    const controls = document.querySelectorAll("[data-state-filter]");
    const fallbackNetwork = {
      id: "bixi-current",
      label: "BIXI courant",
      title: "Stations BIXI en service",
      description: "Stations installees dans le flux GBFS courant, avec disponibilite velo/borne.",
      hasAvailability: true,
      summary: data.stationSummary,
      stations: data.stations,
    };
    const stationNetworks = (data.stationNetworks && data.stationNetworks.length
      ? data.stationNetworks
      : [fallbackNetwork]
    ).map((network) => ({
      ...fallbackNetwork,
      ...network,
      summary: network.summary || data.stationSummary,
      stations: network.stations || data.stations,
    }));
    let currentNetwork = stationNetworks[0];
    let currentFilter = "all";

    function updateNetworkHeader() {
      const summary = currentNetwork.summary || {};
      setText("station-title", currentNetwork.title);
      setText("stationMapTitle", `Carte schématique - ${currentNetwork.title}`);
      setText("stationMapDesc", currentNetwork.description);
      if (currentNetwork.hasAvailability && summary.statusUpdatedUtc) {
        setText(
          "stationUpdated",
          `Mis à jour le ${dateTime.format(new Date(summary.statusUpdatedUtc))}`,
        );
      } else if (summary.sourceDate) {
        setText("stationUpdated", `Référence: export du ${summary.sourceDate}`);
      } else {
        setText("stationUpdated", currentNetwork.description);
      }
    }

    function updateStateControls() {
      controls.forEach((button) => {
        const isAll = button.dataset.stateFilter === "all";
        const disabled = !currentNetwork.hasAvailability && !isAll;
        button.disabled = disabled;
        button.setAttribute("aria-disabled", String(disabled));
        if (!currentNetwork.hasAvailability && isAll) {
          button.classList.add("is-active");
          button.setAttribute("aria-pressed", "true");
        } else if (!currentNetwork.hasAvailability) {
          button.classList.remove("is-active");
          button.setAttribute("aria-pressed", "false");
        }
      });
    }

    function activateStateFilter(button) {
      currentFilter = button.dataset.stateFilter;
      controls.forEach((control) => {
        const isActive = control === button;
        control.classList.toggle("is-active", isActive);
        control.setAttribute("aria-pressed", String(isActive));
      });
    }

    function drawMap() {
      svg.querySelectorAll("g").forEach((group) => group.remove());
      updateNetworkHeader();
      updateStateControls();

      const width = 960;
      const height = 620;
      const pad = 54;
      const stations = currentNetwork.stations;
      const lons = stations.map((station) => station.lon);
      const lats = stations.map((station) => station.lat);
      const minLon = Math.min(...lons);
      const maxLon = Math.max(...lons);
      const minLat = Math.min(...lats);
      const maxLat = Math.max(...lats);
      const ns = "http://www.w3.org/2000/svg";

      const grid = document.createElementNS(ns, "g");
      grid.setAttribute("aria-hidden", "true");
      for (let i = 1; i < 6; i += 1) {
        const x = pad + ((width - pad * 2) * i) / 6;
        const vertical = document.createElementNS(ns, "line");
        vertical.setAttribute("x1", x);
        vertical.setAttribute("x2", x);
        vertical.setAttribute("y1", pad);
        vertical.setAttribute("y2", height - pad);
        vertical.setAttribute("class", "map-grid");
        grid.append(vertical);

        const y = pad + ((height - pad * 2) * i) / 6;
        const horizontal = document.createElementNS(ns, "line");
        horizontal.setAttribute("x1", pad);
        horizontal.setAttribute("x2", width - pad);
        horizontal.setAttribute("y1", y);
        horizontal.setAttribute("y2", y);
        horizontal.setAttribute("class", "map-grid");
        grid.append(horizontal);
      }
      svg.append(grid);

      const halo = document.createElementNS(ns, "ellipse");
      halo.setAttribute("cx", width * 0.5);
      halo.setAttribute("cy", height * 0.53);
      halo.setAttribute("rx", width * 0.35);
      halo.setAttribute("ry", height * 0.32);
      halo.setAttribute("class", "map-halo");
      const backdrop = document.createElementNS(ns, "g");
      backdrop.setAttribute("aria-hidden", "true");
      backdrop.append(halo);
      svg.append(backdrop);

      const layer = document.createElementNS(ns, "g");
      const matchingStations = stations.filter(
        (station) =>
          currentFilter === "all" ||
          (currentNetwork.hasAvailability && station.state === currentFilter),
      );

      stations.forEach((station) => {
        const x = pad + ((station.lon - minLon) / (maxLon - minLon)) * (width - pad * 2);
        const y =
          height -
          pad -
          ((station.lat - minLat) / (maxLat - minLat)) * (height - pad * 2);
        const visible =
          currentFilter === "all" ||
          (currentNetwork.hasAvailability && station.state === currentFilter);
        const state = currentNetwork.hasAvailability ? station.state : "reference";
        const radius = station.capacity
          ? Math.max(2.2, Math.min(7.4, 2.3 + station.capacity / 13))
          : 5.2;
        const point = document.createElementNS(ns, "circle");
        point.setAttribute("cx", x.toFixed(2));
        point.setAttribute("cy", y.toFixed(2));
        point.setAttribute("r", visible ? radius.toFixed(2) : "2.1");
        point.setAttribute(
          "class",
          `station-point station-point-${state}${visible ? "" : " station-point-muted"}`,
        );
        const title = document.createElementNS(ns, "title");
        title.textContent = currentNetwork.hasAvailability
          ? `${station.name}: ${station.bikes} vélos, ${station.docks} bornes libres`
          : `${station.name}: station Longueuil`;
        point.append(title);
        layer.append(point);
      });
      svg.append(layer);

      if (currentNetwork.hasAvailability) {
        const empty = stations.filter((station) => station.state === "empty").length;
        const low = stations.filter((station) => station.state === "low").length;
        const full = stations.filter((station) => station.state === "full").length;
        setText(
          "stationMapSummary",
          `${formatTrips(matchingStations.length)} stations affichées. ${formatTrips(empty)} vides, ${formatTrips(low)} faibles, ${formatTrips(full)} pleines.`,
        );
      } else {
        setText(
          "stationMapSummary",
          `${formatTrips(matchingStations.length)} stations Longueuil affichées. Données de référence sans disponibilité temps réel.`,
        );
      }
    }

    stationNetworks.forEach((network, index) => {
      const button = document.createElement("button");
      button.type = "button";
      button.textContent = network.label;
      button.dataset.stationNetwork = network.id;
      button.classList.toggle("is-active", index === 0);
      button.setAttribute("aria-pressed", String(index === 0));
      button.addEventListener("click", () => {
        currentNetwork = network;
        currentFilter = "all";
        networkControls.querySelectorAll("button").forEach((control) => {
          const isActive = control === button;
          control.classList.toggle("is-active", isActive);
          control.setAttribute("aria-pressed", String(isActive));
        });
        controls.forEach((control) => {
          const isAll = control.dataset.stateFilter === "all";
          control.classList.toggle("is-active", isAll);
          control.setAttribute("aria-pressed", String(isAll));
        });
        drawMap();
      });
      networkControls.append(button);
    });

    controls.forEach((button) => {
      button.addEventListener("click", () => {
        if (button.disabled) {
          return;
        }
        activateStateFilter(button);
        drawMap();
      });
    });

    drawMap();
  }

  function initCharts() {
    const filters = $("#yearFilters");
    const svg = $("#annualTrendChart");
    const caption = $("#chartCaption");
    if (!data.annualTrips) {
      return;
    }
    // Le graphique de tendance annuelle est propre à Montréal; les autres rendus
    // (barres Longueuil/àVélo, panneaux villes, saisonniers) doivent fonctionner même
    // sur une page-fiche qui n'inclut pas ce graphique.
    const hasAnnualTrend = Boolean(filters && svg && caption);
    const rows = [...data.annualTrips].sort((a, b) => a.year - b.year);
    const selectedYears = new Set(rows.map((row) => row.year));
    // Année la plus récente en vedette (vert), années passées en rampe de gris
    // (du plus foncé = récent au plus pâle = ancien) : le présent se lit d'un coup d'œil
    // et la palette reste lisible pour les daltoniens. La rampe est interpolée entre
    // deux bornes qui passent toutes deux le contraste non-texte WCAG 3:1 sur blanc,
    // quel que soit le nombre d'années.
    const heroColor = "#178a5e";
    const heroTextColor = "#1f6e51"; // même vert, ton texte (AA sur blanc)
    const grayDark = [91, 107, 122]; // #5b6b7a — année passée la plus récente (5,5:1)
    const grayLight = [128, 144, 160]; // #8090a0 — année la plus ancienne (3,3:1)
    function seriesColor(list, year) {
      const years = [...new Set(list.map((row) => row.year))].sort((a, b) => b - a);
      if (year === years[0]) {
        return heroColor;
      }
      const rank = Math.max(0, years.indexOf(year) - 1);
      const span = Math.max(1, years.length - 2);
      const t = Math.min(1, rank / span);
      const channel = (i) => Math.round(grayDark[i] + (grayLight[i] - grayDark[i]) * t);
      return `rgb(${channel(0)}, ${channel(1)}, ${channel(2)})`;
    }

    function renderAnnualBars(container, sourceRows, { valueKey = "trips" } = {}) {
      if (!container || !sourceRows.length) {
        return;
      }
      container.replaceChildren();
      const maxValue = Math.max(...sourceRows.map((row) => row[valueKey] || 0));
      sourceRows.forEach((row, index) => {
        const value = row[valueKey] || 0;
        const previousValue = index > 0 ? sourceRows[index - 1][valueKey] || 0 : 0;
        const percentChange = previousValue ? ((value - previousValue) / previousValue) * 100 : null;
        const percentLabel = percentChange === null || row.partial
          ? ""
          : ` (${percentChange >= 0 ? "+" : ""}${fixedOneDecimal.format(percentChange)} %)`;
        const item = document.createElement("div");
        item.className = "annual-row";
        const width = maxValue ? Math.max(4, (value / maxValue) * 100) : 4;
        item.innerHTML = `
          <span class="annual-year">${row.label || row.year}</span>
          <span class="annual-track">
            <span class="annual-bar" style="width: ${width.toFixed(2)}%"></span>
            <span class="annual-value">${formatCompact(value)} trajets${percentLabel}${row.partial ? " · partiel" : ""}</span>
          </span>
        `;
        container.append(item);
      });
    }

    function renderBixiCityAnnualPanels() {
      const container = $("#bixiCityAnnualPanels");
      const note = $("#bixiCityAnnualNote");
      const citySeries = [...(data.bixiCityAnnual || [])].sort((a, b) => a.city.localeCompare(b.city, "fr"));
      if (!container || !citySeries.length) {
        return;
      }
      container.replaceChildren();
      const montrealRows = rows.filter((row) => !row.partial).slice(-4);
      const mergeAnnualRows = (primaryRows, secondaryRows) => {
        const rowsByYear = new Map();
        [...primaryRows, ...secondaryRows].forEach((row) => {
          const existing = rowsByYear.get(row.year);
          if (existing) {
            existing.trips += row.trips || 0;
          } else {
            rowsByYear.set(row.year, { ...row, label: row.label || row.year });
          }
        });
        return [...rowsByYear.values()].sort((a, b) => a.year - b.year);
      };
      const preparedSeries = citySeries.map((city) => {
        const cityRows = city.rows.filter((row) => !row.partial);
        return {
          city: city.city,
          rows: city.city === "Agglomération de Montréal"
            ? mergeAnnualRows(cityRows, montrealRows)
            : cityRows,
        };
      });
      const visibleSeries = preparedSeries.filter((city) => city.rows.length > 1);
      const excludedSeries = preparedSeries.filter((city) => city.rows.length === 1);
      const quebecRows = [...(data.aveloSeasonalRolling || [])]
        .sort((a, b) => a.year - b.year)
        .filter((row) => !row.partial)
        .slice(-4)
        .map((row) => ({
          year: row.year,
          label: row.year,
          trips: row.totalTrips,
          partial: row.partial,
        }));
      const headlineSeries = [
        { city: "Québec", rows: quebecRows },
      ].filter((city) => city.rows.length);

      if (note) {
        if (excludedSeries.length) {
          const cityNames = excludedSeries.map((city) => city.city).join(", ");
          note.textContent = `Les volumes 2026 sont retirés de cette comparaison. Villes exclues: ${cityNames}, parce qu'elles ne comptent qu'une seule année complète dans les données ouvertes.`;
        } else {
          note.textContent = "Les volumes 2026 sont retirés de cette comparaison.";
        }
      }

      [...headlineSeries, ...visibleSeries].sort((a, b) => a.city.localeCompare(b.city, "fr")).forEach((city) => {
        const panel = document.createElement("article");
        panel.className = "annual-panel city-volume-panel";
        const title = document.createElement("h5");
        title.textContent = city.city;
        const bars = document.createElement("div");
        bars.className = "annual-bars";
        panel.append(title, bars);
        container.append(panel);
        renderAnnualBars(bars, city.rows);
      });
    }

    function renderAnnualTrend() {
      const visibleRows = rows.filter((row) => selectedYears.has(row.year));
      svg.replaceChildren();

      const title = document.createElementNS("http://www.w3.org/2000/svg", "title");
      title.id = "annualTrendTitle";
      title.textContent = "Comparaison annuelle des trajets BIXI";
      const desc = document.createElementNS("http://www.w3.org/2000/svg", "desc");
      desc.id = "annualTrendDesc";
      desc.textContent = visibleRows.length
        ? `Années affichées: ${visibleRows.map((row) => row.year).join(", ")}.`
        : "Aucune année affichée.";
      svg.append(title, desc);

      const width = 760;
      const height = 360;
      const margin = { top: 28, right: 28, bottom: 58, left: 76 };
      const plotWidth = width - margin.left - margin.right;
      const plotHeight = height - margin.top - margin.bottom;
      const maxTrips = Math.max(...rows.map((row) => row.trips));
      const yMax = Math.ceil(maxTrips / 1000000) * 1000000;
      const minYear = Math.min(...rows.map((row) => row.year));
      const maxYear = Math.max(...rows.map((row) => row.year));
      const yearSpan = Math.max(1, maxYear - minYear);
      const x = (year) => margin.left + ((year - minYear) / yearSpan) * plotWidth;
      const y = (trips) => margin.top + plotHeight - (trips / yMax) * plotHeight;

      [0, 0.25, 0.5, 0.75, 1].forEach((ratio) => {
        const value = yMax * ratio;
        const yPos = y(value);
        const grid = document.createElementNS("http://www.w3.org/2000/svg", "line");
        grid.setAttribute("x1", String(margin.left));
        grid.setAttribute("x2", String(width - margin.right));
        grid.setAttribute("y1", String(yPos));
        grid.setAttribute("y2", String(yPos));
        grid.setAttribute("class", "annual-grid-line");
        const label = document.createElementNS("http://www.w3.org/2000/svg", "text");
        label.setAttribute("x", String(margin.left - 12));
        label.setAttribute("y", String(yPos + 4));
        label.setAttribute("class", "annual-axis-label annual-axis-label-y");
        label.textContent = formatShortTrips(value);
        svg.append(grid, label);
      });

      rows.forEach((row) => {
        const tick = document.createElementNS("http://www.w3.org/2000/svg", "line");
        tick.setAttribute("x1", String(x(row.year)));
        tick.setAttribute("x2", String(x(row.year)));
        tick.setAttribute("y1", String(height - margin.bottom));
        tick.setAttribute("y2", String(height - margin.bottom + 6));
        tick.setAttribute("class", "annual-axis-tick");
        const label = document.createElementNS("http://www.w3.org/2000/svg", "text");
        label.setAttribute("x", String(x(row.year)));
        label.setAttribute("y", String(height - margin.bottom + 28));
        label.setAttribute("class", "annual-axis-label annual-axis-label-x");
        label.textContent = String(row.year);
        svg.append(tick, label);
      });

      const axisX = document.createElementNS("http://www.w3.org/2000/svg", "line");
      axisX.setAttribute("x1", String(margin.left));
      axisX.setAttribute("x2", String(width - margin.right));
      axisX.setAttribute("y1", String(height - margin.bottom));
      axisX.setAttribute("y2", String(height - margin.bottom));
      axisX.setAttribute("class", "annual-axis-line");
      const axisY = document.createElementNS("http://www.w3.org/2000/svg", "line");
      axisY.setAttribute("x1", String(margin.left));
      axisY.setAttribute("x2", String(margin.left));
      axisY.setAttribute("y1", String(margin.top));
      axisY.setAttribute("y2", String(height - margin.bottom));
      axisY.setAttribute("class", "annual-axis-line");
      svg.append(axisX, axisY);

      if (!visibleRows.length) {
        const empty = document.createElementNS("http://www.w3.org/2000/svg", "text");
        empty.setAttribute("x", String(width / 2));
        empty.setAttribute("y", String(height / 2));
        empty.setAttribute("class", "annual-empty");
        empty.textContent = "Coche au moins une année";
        svg.append(empty);
        caption.textContent = "Aucune année sélectionnée.";
        return;
      }

      const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
      path.setAttribute(
        "d",
        visibleRows
          .map((row, index) => `${index === 0 ? "M" : "L"} ${x(row.year).toFixed(2)} ${y(row.trips).toFixed(2)}`)
          .join(" "),
      );
      path.setAttribute("class", "annual-line");
      svg.append(path);

      visibleRows.forEach((row) => {
        const color = seriesColor(rows, row.year);
        const group = document.createElementNS("http://www.w3.org/2000/svg", "g");
        group.setAttribute("class", row.partial ? "annual-point annual-point-partial" : "annual-point");
        const point = document.createElementNS("http://www.w3.org/2000/svg", "circle");
        point.setAttribute("cx", String(x(row.year)));
        point.setAttribute("cy", String(y(row.trips)));
        point.setAttribute("r", "7");
        point.setAttribute("style", `--point-color: ${color}`);
        const label = document.createElementNS("http://www.w3.org/2000/svg", "text");
        label.setAttribute("x", String(x(row.year)));
        label.setAttribute("y", String(y(row.trips) - 14));
        label.setAttribute("class", "annual-point-label");
        label.textContent = `${row.year} · ${formatShortTrips(row.trips)}${row.partial ? " partiel" : ""}`;
        group.append(point, label);
        svg.append(group);
      });

      caption.textContent = `Trajets annuels BIXI: ${visibleRows.map((row) => row.year).join(", ")}.`;
    }

    if (hasAnnualTrend) {
      // Légende couleur/année, non interactive : toutes les années sont toujours
      // affichées (la dé-sélection d'une année n'apportait rien d'utile).
      rows.forEach((row, index) => {
        const item = document.createElement("span");
        item.className = "year-filter";
        const swatch = document.createElement("span");
        swatch.className = "year-filter-swatch";
        swatch.style.background = seriesColor(rows, row.year);
        const text = document.createElement("span");
        text.textContent = `${row.year}${row.partial ? " partiel" : ""}`;
        item.append(swatch, text);
        filters.append(item);
      });

      renderAnnualTrend();
    }
    // Volumes par année de Montréal : on exclut l'année en cours (partielle).
    renderAnnualBars($("#annualBars"), rows.filter((row) => !row.partial));
    renderAnnualBars(
      $("#longueuilAnnualBars"),
      // Volumes par année de Longueuil : on exclut l'année en cours (partielle).
      ((data.bixiCityAnnual || []).find((city) => city.city === "Longueuil")?.rows || []).filter(
        (row) => !row.partial,
      ),
    );
    renderBixiCityAnnualPanels();
    renderAnnualBars($("#aveloAnnualBars"), [...(data.aveloSeasonalRolling || [])].sort((a, b) => a.year - b.year), {
      valueKey: "totalTrips",
    });

    function initRollingAverageChart({
      filters,
      svg,
      caption,
      sourceRows,
      chartTitle,
      chartDesc,
      captionLabel,
      emptyLabel,
      endLabelMode = "all",
      domainStartDay = null,
      domainEndDay = null,
      showPartialYearNote = false,
    }) {
      const seasonalRows = [...(sourceRows || [])].sort((a, b) => a.year - b.year);
      if (!filters || !svg || !caption || !seasonalRows.length) {
        return;
      }
      const latestPartialYear = Math.max(
        0,
        ...seasonalRows.filter((row) => row.partial).map((row) => row.year),
      );
      const selectedSeasonalYears = new Set(seasonalRows.map((row) => row.year));
      const monthOffsets = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334];
      const monthTicks = [
        [1, "Jan"],
        [32, "Fév"],
        [60, "Mar"],
        [91, "Avr"],
        [121, "Mai"],
        [152, "Juin"],
        [182, "Juil"],
        [213, "Août"],
        [244, "Sept"],
        [274, "Oct"],
        [305, "Nov"],
        [335, "Déc"],
      ];
      const pointDay = (point) => {
        const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(point.date || "");
        if (!match) {
          return point.day;
        }
        const month = Number(match[2]);
        const day = Number(match[3]);
        return monthOffsets[month - 1] + day;
      };
      const inDomain = (point) => {
        const day = pointDay(point);
        return (
          (domainStartDay === null || day >= domainStartDay) &&
          (domainEndDay === null || day <= domainEndDay)
        );
      };

      function renderSeasonalRolling() {
        const visibleRows = seasonalRows.filter((row) => selectedSeasonalYears.has(row.year));
        svg.replaceChildren();

        const labelledBy = (svg.getAttribute("aria-labelledby") || "")
          .split(/\s+/)
          .filter(Boolean);
        const title = document.createElementNS("http://www.w3.org/2000/svg", "title");
        if (labelledBy[0]) {
          title.id = labelledBy[0];
        }
        title.textContent = chartTitle;
        const desc = document.createElementNS("http://www.w3.org/2000/svg", "desc");
        if (labelledBy[1]) {
          desc.id = labelledBy[1];
        }
        desc.textContent = visibleRows.length
          ? `Séries affichées: ${visibleRows.map((row) => row.label || row.year).join(", ")}. ${chartDesc}`
          : "Aucune année affichée.";
        svg.append(title, desc);

        const width = 900;
        const height = 430;
        const margin = { top: 30, right: 30, bottom: 66, left: 42 };
        const plotWidth = width - margin.left - margin.right;
        const plotHeight = height - margin.top - margin.bottom;
        const domainPoints = seasonalRows.flatMap((row) => row.points.filter(inDomain));
        const allValues = domainPoints.map((point) => point.rollingAvg);
        const maxRolling = Math.max(...allValues);
        const yMax = Math.ceil(maxRolling / 10000) * 10000;
        const minDay = domainStartDay ?? Math.min(...domainPoints.map(pointDay));
        const maxDay = domainEndDay ?? Math.max(...domainPoints.map(pointDay));
        const daySpan = Math.max(1, maxDay - minDay);
        const x = (day) => margin.left + ((day - minDay) / daySpan) * plotWidth;
        const y = (value) => margin.top + plotHeight - (value / yMax) * plotHeight;

        [0, 0.25, 0.5, 0.75, 1].forEach((ratio) => {
          const value = yMax * ratio;
          const yPos = y(value);
          const grid = document.createElementNS("http://www.w3.org/2000/svg", "line");
          grid.setAttribute("x1", String(margin.left));
          grid.setAttribute("x2", String(width - margin.right));
          grid.setAttribute("y1", String(yPos));
          grid.setAttribute("y2", String(yPos));
          grid.setAttribute("class", "annual-grid-line");
          const label = document.createElementNS("http://www.w3.org/2000/svg", "text");
          label.setAttribute("x", String(margin.left + 8));
          label.setAttribute("y", String(yPos));
          label.setAttribute("class", "annual-axis-label seasonal-axis-label-y");
          label.textContent = formatTrips(value);
          svg.append(grid, label);
        });

        monthTicks
          .filter(([day]) => day >= minDay && day <= maxDay)
          .forEach(([day, labelText]) => {
            const xPos = x(day);
            const tick = document.createElementNS("http://www.w3.org/2000/svg", "line");
            tick.setAttribute("x1", String(xPos));
            tick.setAttribute("x2", String(xPos));
            tick.setAttribute("y1", String(height - margin.bottom));
            tick.setAttribute("y2", String(height - margin.bottom + 6));
            tick.setAttribute("class", "annual-axis-tick");
            const label = document.createElementNS("http://www.w3.org/2000/svg", "text");
            label.setAttribute("x", String(xPos));
            label.setAttribute("y", String(height - margin.bottom + 28));
            label.setAttribute("class", "annual-axis-label annual-axis-label-x");
            label.textContent = labelText;
            svg.append(tick, label);
          });

        const axisX = document.createElementNS("http://www.w3.org/2000/svg", "line");
        axisX.setAttribute("x1", String(margin.left));
        axisX.setAttribute("x2", String(width - margin.right));
        axisX.setAttribute("y1", String(height - margin.bottom));
        axisX.setAttribute("y2", String(height - margin.bottom));
        axisX.setAttribute("class", "annual-axis-line");
        const axisY = document.createElementNS("http://www.w3.org/2000/svg", "line");
        axisY.setAttribute("x1", String(margin.left));
        axisY.setAttribute("x2", String(margin.left));
        axisY.setAttribute("y1", String(margin.top));
        axisY.setAttribute("y2", String(height - margin.bottom));
        axisY.setAttribute("class", "annual-axis-line");
        svg.append(axisX, axisY);

        if (!visibleRows.length) {
          const empty = document.createElementNS("http://www.w3.org/2000/svg", "text");
          empty.setAttribute("x", String(width / 2));
          empty.setAttribute("y", String(height / 2));
          empty.setAttribute("class", "annual-empty");
          empty.textContent = emptyLabel;
          svg.append(empty);
          caption.textContent = "Aucune année sélectionnée.";
          return;
        }

        visibleRows.forEach((row) => {
          const rowPoints = row.points.filter(inDomain);
          if (!rowPoints.length) {
            return;
          }
          const color = seriesColor(seasonalRows, row.year);
          const isHero = color === heroColor;
          const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
          path.setAttribute(
            "d",
            rowPoints
              .map((point, index) => `${index === 0 ? "M" : "L"} ${x(pointDay(point)).toFixed(2)} ${y(point.rollingAvg).toFixed(2)}`)
              .join(" "),
          );
          path.setAttribute("class", isHero ? "seasonal-line seasonal-line-hero" : "seasonal-line");
          path.setAttribute("style", `--line-color: ${color}`);
          svg.append(path);

          const showEndLabel = endLabelMode === "all"
            || (endLabelMode === "partial" && row.partial)
            || (endLabelMode === "latest-partial" && row.year === latestPartialYear);
          if (showEndLabel) {
            const lastPoint = rowPoints[rowPoints.length - 1];
            const label = document.createElementNS("http://www.w3.org/2000/svg", "text");
            label.setAttribute("x", String(Math.min(width - margin.right - 6, x(pointDay(lastPoint)) + 8)));
            label.setAttribute("y", String(y(lastPoint.rollingAvg) + 4));
            label.setAttribute("class", "seasonal-line-label");
            // Le texte utilise le ton lisible (AA) ; le trait garde le ton vif.
            label.setAttribute("style", `--line-color: ${isHero ? heroTextColor : color}`);
            label.textContent = isHero
              ? `${row.label || row.year} · ${formatCompact(lastPoint.rollingAvg)}/j`
              : row.label || `${row.year}${row.partial ? " partiel" : ""}`;
            svg.append(label);
          }
        });
        caption.textContent = `${captionLabel}: ${visibleRows.map((row) => row.label || row.year).join(", ")}.${partialYearNote()}`;
      }

      // Année en cours : date de fin des données et cumul comparé à la même période
      // de l'année précédente (calculé, donc jamais périmé dans un texte statique).
      function partialYearNote() {
        if (!showPartialYearNote) {
          return "";
        }
        const current = seasonalRows.find((row) => row.year === latestPartialYear);
        if (!current || !current.lastDate || !selectedSeasonalYears.has(current.year)) {
          return "";
        }
        const endLabel = dayMonth.format(new Date(`${current.lastDate}T12:00:00Z`));
        const endKey = current.lastDate.slice(5);
        const cumulative = (row) => row.points
          .filter((point) => (point.date || "").slice(5) <= endKey)
          .reduce((sum, point) => sum + (point.trips || 0), 0);
        const currentTotal = cumulative(current);
        let note = ` ${current.year} : données ouvertes jusqu'au ${endLabel}, ${formatCompact(currentTotal)} trajets`;
        const previous = seasonalRows.find((row) => row.year === current.year - 1 && !row.partial);
        const previousTotal = previous ? cumulative(previous) : 0;
        if (previousTotal) {
          const change = ((currentTotal - previousTotal) / previousTotal) * 100;
          note += ` (${change >= 0 ? "+" : ""}${fixedOneDecimal.format(change)} % par rapport au ${endLabel} ${previous.year})`;
        }
        return `${note}.`;
      }

      seasonalRows.forEach((row, index) => {
        // Bouton-toggle (sans case à cocher) : l'état dé-sélectionné est grisé.
        const button = document.createElement("button");
        button.type = "button";
        button.className = "year-toggle";
        button.setAttribute("aria-pressed", "true");
        const swatch = document.createElement("span");
        swatch.className = "year-filter-swatch";
        swatch.style.background = seriesColor(seasonalRows, row.year);
        const text = document.createElement("span");
        text.textContent = row.label || `${row.year}${row.partial ? " partiel" : ""}`;
        button.append(swatch, text);
        button.addEventListener("click", () => {
          const nowOn = !selectedSeasonalYears.has(row.year);
          if (nowOn) {
            selectedSeasonalYears.add(row.year);
          } else {
            selectedSeasonalYears.delete(row.year);
          }
          button.classList.toggle("is-off", !nowOn);
          button.setAttribute("aria-pressed", String(nowOn));
          renderSeasonalRolling();
        });
        filters.append(button);
      });
      renderSeasonalRolling();
    }

    initRollingAverageChart({
      filters: $("#seasonalYearFilters"),
      svg: $("#seasonalRollingChart"),
      caption: $("#seasonalChartCaption"),
      sourceRows: data.seasonalRolling,
      chartTitle: "Chaque saison BIXI a battu la précédente jusqu'en 2025, 2026 fait jeu égal — moyenne mobile sur 15 jours",
      chartDesc: "Moyenne mobile de 15 jours des trajets BIXI.",
      captionLabel: "Moyenne glissante 15 jours",
      emptyLabel: "Coche au moins une année",
      endLabelMode: "latest-partial",
      showPartialYearNote: true,
    });

    initRollingAverageChart({
      filters: $("#aveloSeasonalYearFilters"),
      svg: $("#aveloSeasonalRollingChart"),
      caption: $("#aveloSeasonalChartCaption"),
      sourceRows: data.aveloSeasonalRolling,
      chartTitle: "àVélo : chaque saison dépasse la précédente — moyenne glissante sur 15 jours",
      chartDesc: "Séries saisonnières calibrées à partir des repères publiés et des scénarios àVélo, cadrées d'avril à novembre.",
      captionLabel: "Moyenne glissante 15 jours àVélo, avril-novembre",
      emptyLabel: "Coche la série àVélo",
      // Seule l'année héros est étiquetée en bout de courbe : les étiquettes grises
      // des années passées ne passaient pas le contraste AA, la légende suffit.
      endLabelMode: "latest-partial",
      domainStartDay: 91,
      domainEndDay: 334,
    });
  }

  function initCoverage() {
    const rows = [...data.coverage];
    const table = $("#coverageRows");
    if (!table) {
      return;
    }
    const maxCoverage = Math.max(...rows.map((row) => row.stationsPer10k));

    function renderHighlights() {
      const container = $("#coverageHighlights");
      const byCoverage = [...rows].sort((a, b) => b.stationsPer10k - a.stationsPer10k)[0];
      const byWalk = [...rows].sort((a, b) => a.avgWalkMin - b.avgWalkMin)[0];
      const byPressure = [...rows].sort(
        (a, b) => b.residentsPerStation - a.residentsPerStation,
      )[0];
      const items = [
        {
          label: "Densité la plus forte",
          value: byCoverage.arrondissement,
          detail: `${formatDecimal(byCoverage.stationsPer10k)} stations / 10k`,
        },
        {
          label: "Accès le plus rapide",
          value: byWalk.arrondissement,
          detail: `${formatDecimal(byWalk.avgWalkMin)} min à pied en moyenne`,
        },
        {
          label: "Pression la plus élevée",
          value: byPressure.arrondissement,
          detail: `${formatTrips(Math.round(byPressure.residentsPerStation))} résidents / station`,
        },
      ];
      container.innerHTML = items
        .map(
          (item) => `
            <article class="highlight-item">
              <span>${escapeHtml(item.label)}</span>
              <strong>${escapeHtml(item.value)}</strong>
              <small>${escapeHtml(item.detail)}</small>
            </article>
          `,
        )
        .join("");
    }

    function sortedRows(mode) {
      const sorters = {
        coverage: (a, b) => b.stationsPer10k - a.stationsPer10k,
        walk: (a, b) => a.avgWalkMin - b.avgWalkMin,
        stations: (a, b) => b.stations - a.stations,
        pressure: (a, b) => b.residentsPerStation - a.residentsPerStation,
      };
      return [...rows].sort(sorters[mode] || sorters.coverage);
    }

    function renderRows(mode = "coverage") {
      table.innerHTML = sortedRows(mode)
        .map((row) => {
          const width = Math.max(3, (row.stationsPer10k / maxCoverage) * 100);
          return `
            <tr>
              <td class="borough-cell" data-label="Arrondissement">
                <span class="borough-name">${escapeHtml(row.arrondissement)}</span>
                <span class="rank-label">Rang couverture ${row.rankStationsPer10k}</span>
              </td>
              <td data-label="Stations">${formatTrips(row.stations)}</td>
              <td class="bar-cell" data-label="Stations / 10k">
                ${formatDecimal(row.stationsPer10k)}
                <span class="mini-track"><span class="mini-bar" style="width: ${width.toFixed(2)}%"></span></span>
              </td>
              <td data-label="Marche moyenne">${formatDecimal(row.avgWalkMin)} min</td>
              <td data-label="Résidents / station">${formatTrips(Math.round(row.residentsPerStation))}</td>
            </tr>
          `;
        })
        .join("");
    }

    document.querySelectorAll("[data-coverage-sort]").forEach((button) => {
      button.addEventListener("click", () => {
        const mode = button.dataset.coverageSort;
        document.querySelectorAll("[data-coverage-sort]").forEach((control) => {
          control.classList.toggle("is-active", control === button);
        });
        renderRows(mode);
      });
    });

    renderHighlights();
    renderRows();
  }

  function initAnimations() {
    const layouts = document.querySelectorAll("[data-animation-city]");
    if (!layouts.length) {
      return;
    }

    function setNodeText(node, value) {
      if (node) {
        node.textContent = value;
      }
    }

    layouts.forEach((layout) => {
      const cityAnimations = data.animations.filter(
        (animation) => animation.city === layout.dataset.animationCity,
      );
      if (!cityAnimations.length) {
        return;
      }

      const tabs = layout.querySelector(".animation-tabs");
      const frame = layout.querySelector("[data-animation-frame]");
      const frameShell = layout.querySelector(".frame-shell");
      const placeholder = layout.querySelector(".frame-placeholder");
      const loadButton = layout.querySelector("[data-load-animation]");
      const openLink = layout.querySelector("[data-animation-open]");
      const rendered = layout.querySelector("[data-animation-rendered]");
      const peak = layout.querySelector("[data-animation-peak]");
      const duration = layout.querySelector("[data-animation-duration]");
      const description = layout.querySelector("[data-animation-description]");
      const frameTitle = layout.querySelector("[data-frame-title]");
      const currentPage = window.location.pathname.split("/").pop() || "index.html";
      const returnTarget = `../../${currentPage}#${layout.closest(".animation-module")?.id || "top"}`;
      let selected = cityAnimations[0];
      let loaded = false;

      function loadFrame() {
        loaded = true;
        if (frame && frame.getAttribute("src") !== selected.html) {
          frame.src = selected.html;
        }
        frameShell?.classList.add("is-loaded");
        placeholder?.setAttribute("aria-hidden", "true");
      }

      function setSelected(animation, shouldLoad = loaded) {
        selected = animation;
        tabs?.querySelectorAll("button").forEach((button) => {
          const active = button.dataset.animationId === animation.id;
          button.classList.toggle("is-active", active);
          button.setAttribute("aria-selected", String(active));
        });
        setNodeText(
          rendered,
          formatTrips(animation.rendered_rows || animation.tripCountInExport || 0),
        );
        setNodeText(peak, formatHour(animation.peakHour));
        setNodeText(
          duration,
          animation.averageDurationMin
            ? `${formatDecimal(animation.averageDurationMin)} min`
            : "--",
        );
        setNodeText(description, animation.description);
        setNodeText(frameTitle, animation.label);
        if (openLink) {
          openLink.href = `${animation.html}?retour=${encodeURIComponent(returnTarget)}`;
        }
        if (frame) {
          frame.title = animation.city === "quebec"
            ? `Simulation ${animation.label}`
            : `Animation ${animation.label}`;
        }
        if (shouldLoad) {
          loadFrame();
        } else {
          frameShell?.classList.remove("is-loaded");
          frame?.removeAttribute("src");
        }
      }

      cityAnimations.forEach((animation, index) => {
        const button = document.createElement("button");
        button.type = "button";
        button.textContent = cityAnimations.length > 1 ? animation.label : "Voir l'animation";
        button.dataset.animationId = animation.id;
        button.setAttribute("role", "tab");
        button.setAttribute("aria-selected", index === 0 ? "true" : "false");
        button.classList.toggle("is-active", index === 0);
        button.addEventListener("click", () => setSelected(animation, true));
        tabs?.append(button);
      });

      loadButton?.addEventListener("click", loadFrame);
      setSelected(selected, false);

      if ("IntersectionObserver" in window) {
        const observer = new IntersectionObserver(
          (entries) => {
            if (entries.some((entry) => entry.isIntersecting)) {
              loadFrame();
              observer.disconnect();
            }
          },
          { rootMargin: "220px" },
        );
        observer.observe(layout.closest(".animation-module") || layout);
      }
    });
  }

  function initPedestrians() {
    const pedestrians = data.pedestrians;
    if (!pedestrians) {
      return;
    }

    const summary = pedestrians.summary250m;
    const methodology = pedestrians.methodology || {};
    const maxRadiusCollisions = Math.max(
      ...pedestrians.radius.map((row) => row.collisions),
    );
    const maxTypeCollisions = Math.max(
      ...pedestrians.placeTypes.map((row) => row.collisions),
    );

    setText("pedPlaces", formatTrips(summary.placesAnalyzed));
    setText("pedCollisions", formatTrips(summary.collisions));
    setText("pedSeriousFatal", formatTrips(summary.seriousFatal));
    setText("pedDeaths", formatTrips(summary.deaths));
    setText("pedScope", pedestrians.scope);
    setText("pedRadius", `${formatTrips(methodology.mainRadiusM || 250)} m`);
    setText("pedHistorical", methodology.historicalPeriod || "2012-2021");
    setText(
      "pedRecent",
      `${methodology.recentPeriod || "2022-2024"}; ${methodology.partialPeriod || "2025"}`,
    );

    const radiusBars = $("#pedRadiusBars");
    if (radiusBars) {
      radiusBars.innerHTML = pedestrians.radius
        .map((row) => {
          const width = Math.max(4, (row.collisions / maxRadiusCollisions) * 100);
          return `
            <article class="ped-radius-row">
              <div>
                <strong>${formatTrips(row.radiusM)} m</strong>
                <span>${formatDecimal(row.shareCollisionsPct)} % des collisions piétonnes montréalaises</span>
              </div>
              <div class="ped-radius-track">
                <span class="ped-radius-bar" style="width: ${width.toFixed(2)}%"></span>
              </div>
              <dl>
                <div><dt>Collisions</dt><dd>${formatTrips(row.collisions)}</dd></div>
                <div><dt>Graves/mortelles</dt><dd>${formatTrips(row.seriousFatal)}</dd></div>
                <div><dt>Décès</dt><dd>${formatTrips(row.deaths)}</dd></div>
              </dl>
            </article>
          `;
        })
        .join("");
    }

    const typeCards = $("#pedTypeCards");
    if (typeCards) {
      typeCards.innerHTML = pedestrians.placeTypes
        .map((row) => {
          const width = Math.max(4, (row.collisions / maxTypeCollisions) * 100);
          return `
            <article class="ped-type-card">
              <span>${escapeHtml(row.type)}</span>
              <strong>${formatTrips(row.collisions)}</strong>
              <small>${formatTrips(row.places)} lieux · ${formatTrips(row.seriousFatal)} graves/mortelles · ${formatTrips(row.deaths)} décès</small>
              <span class="mini-track"><span class="mini-bar ped-mini-bar" style="width: ${width.toFixed(2)}%"></span></span>
            </article>
          `;
        })
        .join("");
    }

    const axisRows = $("#pedAxisRows");
    if (axisRows) {
      axisRows.innerHTML = pedestrians.topAxes
        .map(
          (row) => `
            <tr>
              <td class="borough-cell" data-label="Axe">
                <span class="borough-name">${escapeHtml(row.street)}</span>
                <span class="rank-label">${formatTrips(row.city2012_2021)} Ville 2012-2021 · ${formatTrips(row.visionZero2022_2024)} VZ 2022-2024</span>
              </td>
              <td data-label="Collisions">${formatTrips(row.collisions)}</td>
              <td data-label="Graves/mortelles">${formatTrips(row.seriousFatal)}</td>
              <td data-label="Décès">${formatTrips(row.deaths)}</td>
              <td data-label="Camions lourds">${formatTrips(row.heavyTrucks)}</td>
              <td data-label="Autobus/minibus">${formatTrips(row.busMinibus)}</td>
            </tr>
          `,
        )
        .join("");
    }

    const placeRows = $("#pedPlaceRows");
    if (placeRows) {
      placeRows.innerHTML = pedestrians.topPlaces
        .map(
          (row) => `
            <tr>
              <td class="borough-cell" data-label="Lieu">
                <span class="borough-name">${escapeHtml(row.name)}</span>
                <span class="rank-label">${escapeHtml(row.address)}</span>
              </td>
              <td data-label="Type">${escapeHtml(row.type)}</td>
              <td data-label="Secteur">${escapeHtml(row.borough || row.municipality)}</td>
              <td data-label="Collisions">${formatTrips(row.collisions)}</td>
              <td data-label="Graves/mortelles">${formatTrips(row.seriousFatal)}</td>
              <td data-label="Décès">${formatTrips(row.deaths)}</td>
            </tr>
          `,
        )
        .join("");
    }

    const recentBoroughs = $("#pedRecentBoroughs");
    if (recentBoroughs) {
      recentBoroughs.innerHTML = pedestrians.recentBoroughs
        .slice(0, 6)
        .map(
          (row) => `
            <article class="ped-compact-row">
              <strong>${escapeHtml(row.borough)}</strong>
              <span>${formatTrips(row.seriousFatal)} graves/décès · ${formatTrips(row.deaths)} décès · maj ${escapeHtml(row.updatedMonth)}</span>
            </article>
          `,
        )
        .join("");
    }

    const monthly2025 = $("#pedMonthly2025");
    if (monthly2025) {
      monthly2025.innerHTML = pedestrians.monthly2025
        .slice(0, 6)
        .map(
          (row) => `
            <article class="ped-compact-row">
              <strong>${escapeHtml(row.month)}</strong>
              <span>${formatTrips(row.seriousFatal)} graves/décès piétons · ${formatTrips(row.deaths)} décès</span>
            </article>
          `,
        )
        .join("");
    }
  }

  function initQuebecEcoCompteur() {
    const eco = data.quebecEcoCompteur;
    const svg = $("#qcecMonthlyChart");
    if (!eco || !svg) {
      return;
    }
    const ns = "http://www.w3.org/2000/svg";
    // On exclut le ou les mois de démarrage (rampUp, ex. avril 2025) : réseau en
    // cours d'installation, non représentatif des passages mensuels.
    const monthly = (eco.monthly || []).filter((row) => !row.rampUp);
    const statsEl = $("#qcecStats");
    const caption = $("#qcecMonthlyCaption");
    const growthEl = $("#qcecGrowthBars");
    const growthNote = $("#qcecGrowthNote");

    if (statsEl) {
      const cards = [
        { value: `~${formatCompact(eco.cumulative)}`, label: `passages cumulés depuis ${eco.since}` },
        { value: String(eco.counterCount), label: "compteurs permanents (réseau stable)" },
      ];
      if (eco.peak) {
        cards.push({ value: formatCompact(eco.peak.total), label: `pic — ${eco.peak.label}` });
      }
      if (eco.trough) {
        cards.push({ value: formatCompact(eco.trough.total), label: `creux — ${eco.trough.label}` });
      }
      statsEl.replaceChildren();
      cards.forEach((card) => {
        const cell = document.createElement("div");
        cell.className = "qcec-stat";
        const value = document.createElement("strong");
        value.className = "qcec-stat-value";
        value.textContent = card.value;
        const label = document.createElement("span");
        label.className = "qcec-stat-label";
        label.textContent = card.label;
        cell.append(value, label);
        statsEl.append(cell);
      });
    }

    svg.replaceChildren();
    const title = document.createElementNS(ns, "title");
    title.id = "qcecMonthlyTitle";
    title.textContent = "L'écart hiver-été se compte en multiples — passages vélo par mois à Québec";
    const desc = document.createElementNS(ns, "desc");
    desc.id = "qcecMonthlyDesc";
    desc.textContent = monthly.length
      ? `Passages vélo mensuels, de ${monthly[0].label} à ${monthly[monthly.length - 1].label}.`
      : "Aucune donnée disponible.";
    svg.append(title, desc);

    if (monthly.length) {
      const width = 760;
      const height = 360;
      const margin = { top: 24, right: 20, bottom: 64, left: 64 };
      const plotWidth = width - margin.left - margin.right;
      const plotHeight = height - margin.top - margin.bottom;
      const baseline = margin.top + plotHeight;
      const maxValue = Math.max(...monthly.map((row) => row.total));
      const yMax = Math.max(100000, Math.ceil(maxValue / 100000) * 100000);
      const y = (value) => margin.top + plotHeight - (value / yMax) * plotHeight;
      const slot = plotWidth / monthly.length;
      const barWidth = Math.min(34, slot * 0.62);

      const monthlyByKey = new Map(monthly.map((entry) => [`${entry.year}-${entry.month}`, entry]));
      const tipHost = svg.closest("#comptage-quebec") || svg.closest(".qcec-chart-wrap");
      let tip = tipHost ? tipHost.querySelector(".qcec-tip") : null;
      if (tipHost && !tip) {
        tip = document.createElement("div");
        tip.className = "qcec-tip";
        tip.setAttribute("hidden", "");
        tipHost.appendChild(tip);
      }
      const hideTip = () => {
        if (tip) {
          tip.setAttribute("hidden", "");
        }
      };
      const showTip = (row, rect) => {
        if (!tip || !tipHost) {
          return;
        }
        tip.replaceChildren();
        const state = row.partial ? " · mois en cours" : row.rampUp ? " · mise en service" : "";
        const current = document.createElement("strong");
        current.className = "qcec-tip-label";
        current.textContent = `${row.label} : ${formatTrips(row.total)}${state}`;
        tip.append(current);
        const prev = monthlyByKey.get(`${row.year - 1}-${row.month}`);
        // Comparaison uniquement quand elle est lisible : on l'omet pour avril 2026
        // (base = mois de mise en service) et pour le mois en cours (partiel).
        if (prev && prev.total && !prev.rampUp && !row.partial) {
          const prevLine = document.createElement("span");
          prevLine.className = "qcec-tip-prev";
          prevLine.textContent = `${prev.label} : ${formatTrips(prev.total)}`;
          const pct = ((row.total - prev.total) / prev.total) * 100;
          const delta = document.createElement("span");
          delta.className = "qcec-tip-delta " + (pct >= 0 ? "is-up" : "is-down");
          delta.textContent = `${pct >= 0 ? "+" : ""}${fixedOneDecimal.format(pct)} % sur un an`;
          tip.append(prevLine, delta);
        }
        const hostRect = tipHost.getBoundingClientRect();
        const barRect = rect.getBoundingClientRect();
        tip.style.left = `${barRect.left - hostRect.left + barRect.width / 2}px`;
        tip.style.top = `${barRect.top - hostRect.top}px`;
        tip.removeAttribute("hidden");
      };

      [0, 0.25, 0.5, 0.75, 1].forEach((ratio) => {
        const value = yMax * ratio;
        const yPos = y(value);
        const grid = document.createElementNS(ns, "line");
        grid.setAttribute("x1", String(margin.left));
        grid.setAttribute("x2", String(width - margin.right));
        grid.setAttribute("y1", String(yPos));
        grid.setAttribute("y2", String(yPos));
        grid.setAttribute("class", "annual-grid-line");
        const label = document.createElementNS(ns, "text");
        label.setAttribute("x", String(margin.left - 10));
        label.setAttribute("y", String(yPos + 4));
        label.setAttribute("class", "annual-axis-label annual-axis-label-y");
        label.textContent = value === 0 ? "0" : `${number.format(Math.round(value / 1000))} k`;
        svg.append(grid, label);
      });

      let lastYear = null;
      monthly.forEach((row, index) => {
        const cx = margin.left + slot * index + slot / 2;
        const top = y(row.total);
        const rect = document.createElementNS(ns, "rect");
        rect.setAttribute("x", (cx - barWidth / 2).toFixed(1));
        rect.setAttribute("y", top.toFixed(1));
        rect.setAttribute("width", barWidth.toFixed(1));
        rect.setAttribute("height", Math.max(0, baseline - top).toFixed(1));
        rect.setAttribute("rx", "3");
        let cls = "qcec-col";
        if (row.partial) {
          cls += " qcec-col-partial";
        } else if (row.rampUp) {
          cls += " qcec-col-ramp";
        }
        rect.setAttribute("class", cls);
        rect.addEventListener("mouseenter", () => showTip(row, rect));
        svg.append(rect);

        const monthLabel = document.createElementNS(ns, "text");
        monthLabel.setAttribute("x", String(cx));
        monthLabel.setAttribute("y", String(baseline + 16));
        monthLabel.setAttribute("class", "qcec-col-label");
        monthLabel.textContent = row.shortLabel;
        svg.append(monthLabel);

        if (row.year !== lastYear) {
          const yearLabel = document.createElementNS(ns, "text");
          yearLabel.setAttribute("x", String(cx));
          yearLabel.setAttribute("y", String(baseline + 34));
          yearLabel.setAttribute("class", "qcec-col-year");
          yearLabel.textContent = String(row.year);
          svg.append(yearLabel);
          lastYear = row.year;
        }
      });

      const axisX = document.createElementNS(ns, "line");
      axisX.setAttribute("x1", String(margin.left));
      axisX.setAttribute("x2", String(width - margin.right));
      axisX.setAttribute("y1", String(baseline));
      axisX.setAttribute("y2", String(baseline));
      axisX.setAttribute("class", "annual-axis-line");
      svg.append(axisX);

      svg.addEventListener("mouseleave", hideTip);
    }

    if (caption && monthly.length) {
      const last = monthly[monthly.length - 1];
      caption.textContent = `Passages vélo par mois, ${monthly[0].label} → ${last.label}${last.partial ? " (mois en cours)" : ""}. ${eco.counterCount} compteurs permanents.`;
    }

    const growth = eco.growth;
    if (growth && growthEl) {
      if (growthNote && growth.counters.length) {
        const lead = growth.counters[0];
        const netPct = growth.networkDeltaPct;
        const sign = (value) => (value >= 0 ? "+" : "");
        growthNote.textContent =
          `Les ${eco.counterCount} compteurs sont entrés en service en même temps (${eco.since}); ` +
          `la comparaison se fait donc à saison égale, ${growth.fromLabel} → ${growth.toLabel}. ` +
          `Le réseau global est resté quasi stable (${sign(netPct)}${fixedOneDecimal.format(netPct)} %), ` +
          `tandis que « ${lead.name} » a connu la plus forte hausse (${sign(lead.deltaPct)}${fixedOneDecimal.format(lead.deltaPct)} %).`;
      }
      growthEl.replaceChildren();
      const maxTo = Math.max(...growth.counters.map((counter) => counter.to));
      growth.counters.forEach((counter, index) => {
        const row = document.createElement("div");
        row.className = "annual-row qcec-grow-row" + (index === 0 ? " qcec-grow-row-lead" : "");
        const name = document.createElement("span");
        name.className = "annual-year qcec-grow-name";
        name.textContent = counter.name;
        const track = document.createElement("span");
        track.className = "annual-track";
        const bar = document.createElement("span");
        bar.className = "annual-bar qcec-grow-bar";
        const width = maxTo ? Math.max(4, (counter.to / maxTo) * 100) : 4;
        bar.style.width = `${width.toFixed(2)}%`;
        const value = document.createElement("span");
        value.className = "annual-value";
        value.append(document.createTextNode(`${formatTrips(counter.to)} en ${growth.toLabel} `));
        if (counter.deltaPct !== null && counter.deltaPct !== undefined) {
          const badge = document.createElement("span");
          badge.className = "qcec-delta " + (counter.deltaPct >= 0 ? "is-up" : "is-down");
          badge.textContent = `${counter.deltaPct >= 0 ? "+" : ""}${fixedOneDecimal.format(counter.deltaPct)} %`;
          value.append(badge);
        }
        track.append(bar, value);
        row.append(name, track);
        growthEl.append(row);
      });
    }
  }

  // Carte de la navette en auto (Grand Montréal) — mono-variable, granularité
  // maximale : secteurs de recensement de la RMR (986 avec taux publié), avec
  // couche municipale CMM en repérage et en secours hors RMR.
  function initTransitPotential() {
    [
      { data: window.OBS_TRANSIT_POTENTIEL, svg: "#tcPotentialMap", legend: "#tcPotentialLegend" },
      { data: window.OBS_TRANSIT_POTENTIEL_QC, svg: "#tcPotentialMapQc", legend: "#tcPotentialLegendQc" },
    ].forEach((config) => renderCommuteMap(config));
  }

  function renderCommuteMap({ data: source, svg: svgSel, legend: legendSel }) {
    const svg = $(svgSel);
    if (!source || !svg || !source.secteurs) {
      return;
    }
    const ns = "http://www.w3.org/2000/svg";
    const unites = source.unites;
    const secteurs = source.secteurs;

    // Échelle absolue : 25 % (froid) -> 95 % (chaud), bornée aux extrêmes
    // observés pour garder de la résolution dans la plage utile.
    const MIN = 25;
    const MAX = 95;
    const COLD = [42, 111, 151];
    const MID = [232, 205, 122];
    const HOT = [200, 71, 58];
    const lerp = (a, b, t) => Math.round(a + (b - a) * t);
    const heatColor = (pct) => {
      const t = Math.min(1, Math.max(0, (pct - MIN) / (MAX - MIN)));
      const [from, to, u] = t < 0.5 ? [COLD, MID, t * 2] : [MID, HOT, (t - 0.5) * 2];
      return `rgb(${lerp(from[0], to[0], u)}, ${lerp(from[1], to[1], u)}, ${lerp(from[2], to[2], u)})`;
    };

    svg.replaceChildren();
    const title = document.createElementNS(ns, "title");
    title.id = svg.id + "Title";
    title.textContent = "Part de la navette en auto par secteur de recensement";
    const desc = document.createElementNS(ns, "desc");
    desc.id = svg.id + "Desc";
    desc.textContent =
      "Carte choroplèthe du Grand Montréal; plus la teinte est chaude, plus la part des travailleurs se déplaçant en auto est élevée.";
    svg.append(title, desc);

    const tipHost = svg.closest(".tcpot-map-panel");
    let tip = tipHost ? tipHost.querySelector(".tcpot-tip") : null;
    if (tipHost && !tip) {
      tip = document.createElement("div");
      tip.className = "qcec-tip tcpot-tip";
      tip.setAttribute("hidden", "");
      tipHost.append(tip);
    }
    const pathOf = (rings) =>
      rings.map((ring) => "M" + ring.map(([x, y]) => `${x} ${y}`).join("L") + "Z").join(" ");
    let tipTimer = null;
    let activeAnchor = null; // ancre suivie pendant les pan/zoom
    // iOS émet des événements souris émulés autour du tap : on note le type de
    // pointeur réel pour ignorer le suivi "hover" quand l'interaction est tactile.
    let lastPointerType = "mouse";
    svg.addEventListener("pointerdown", (event) => {
      lastPointerType = event.pointerType || "mouse";
    }, true);
    const hideTip = () => {
      if (tip) tip.setAttribute("hidden", "");
      clearTimeout(tipTimer);
      activeAnchor = null;
    };
    // iOS/mobile : l'infobulle se referme d'elle-même et au moindre défilement.
    window.addEventListener("scroll", hideTip, { passive: true });
    const placeTip = (event) => {
      if (!tip || !tipHost) return;
      const rect = tipHost.getBoundingClientRect();
      tip.style.left = `${Math.min(rect.width - 20, event.clientX - rect.left + 14)}px`;
      tip.style.top = `${event.clientY - rect.top + 14}px`;
    };
    // centroïde de l'anneau principal (unités SVG) — point d'ancrage de l'infobulle
    const ringCentroid = (rings) => {
      let best = null;
      for (const ring of rings) {
        let a = 0, cx = 0, cy = 0;
        for (let i = 0; i < ring.length - 1; i++) {
          const cross = ring[i][0] * ring[i + 1][1] - ring[i + 1][0] * ring[i][1];
          a += cross;
          cx += (ring[i][0] + ring[i + 1][0]) * cross;
          cy += (ring[i][1] + ring[i + 1][1]) * cross;
        }
        if (!a) continue;
        const area = Math.abs(a / 2);
        if (!best || area > best.area) best = { area, x: cx / (3 * a), y: cy / (3 * a) };
      }
      return best ? [best.x, best.y] : null;
    };
    // place l'infobulle centrée au-dessus d'un point exprimé en unités SVG
    const placeTipAtAnchor = (anchor) => {
      if (!tip || !tipHost) return;
      const svgRect = svg.getBoundingClientRect();
      const panelRect = tipHost.getBoundingClientRect();
      const px = svgRect.left - panelRect.left + ((anchor[0] - vb.x) / vb.w) * svgRect.width;
      const py = svgRect.top - panelRect.top + ((anchor[1] - vb.y) / vb.h) * svgRect.height;
      // le CSS de .qcec-tip centre déjà la fenêtre au-dessus du point
      // (translate(-50%, -100% - 9px)) : on pose l'ancre telle quelle, bornée
      // pour que la fenêtre reste dans le panneau.
      const w = tip.offsetWidth || 130;
      const h = tip.offsetHeight || 46;
      tip.style.left = `${Math.min(Math.max(px, w / 2 + 6), Math.max(w / 2 + 6, panelRect.width - w / 2 - 6))}px`;
      tip.style.top = `${Math.max(h + 15, py)}px`;
    };
    const renderTip = (lines) => {
      if (!tip) return;
      tip.innerHTML = lines
        .map((l, i) => `<span class="tcpot-tip-line${i === 0 ? " tcpot-tip-name" : ""}">${l}</span>`)
        .join("");
      tip.removeAttribute("hidden");
    };
    // affichage ancré (magnétique) + minuterie de fermeture — utilisé par le tap
    // tactile (pointerup) et par le clic souris.
    const showAnchored = (data) => {
      renderTip(data.lines);
      activeAnchor = data.anchor || null;
      if (data.anchor) placeTipAtAnchor(data.anchor);
      clearTimeout(tipTimer);
      tipTimer = setTimeout(hideTip, 3500);
    };
    const attachTip = (el, lines, anchor) => {
      el._tipData = { lines, anchor };
      el.addEventListener("click", (event) => {
        // le tap tactile est déjà géré au pointerup; on ignore le click émulé d'iOS
        if (lastPointerType === "touch") return;
        showAnchored({ lines, anchor });
        if (!anchor) placeTip(event);
      });
      el.addEventListener("mouseenter", () => {
        if (lastPointerType !== "touch") renderTip(lines);
      });
      el.addEventListener("focus", () => renderTip(lines));
      el.addEventListener("mousemove", (event) => {
        if (lastPointerType !== "touch") placeTip(event);
      });
      el.addEventListener("mouseleave", () => {
        if (lastPointerType !== "touch") hideTip();
      });
      el.addEventListener("blur", hideTip);
    };
    const pctLabel = (pct) =>
      pct === null ? "donnée non publiée" : `${fixedOneDecimal.format(pct)} % en auto`;

    // 1) couche de secours : unités CMM hors RMR (aucun secteur ne les couvre)
    unites
      .filter((row) => !row.hasTracts)
      .forEach((row) => {
        const el = document.createElementNS(ns, "path");
        el.setAttribute("d", pathOf(row.rings));
        el.setAttribute("class", "tcpot-shape");
        el.style.fill = row.autoPct === null ? "var(--surface-soft)" : heatColor(row.autoPct);
        attachTip(el, [`<strong>${row.name}</strong>`, pctLabel(row.autoPct)], ringCentroid(row.rings));
        svg.append(el);
      });

    // 2) secteurs de recensement (granularité maximale)
    secteurs.forEach((row) => {
      const el = document.createElementNS(ns, "path");
      el.setAttribute("d", pathOf(row.rings));
      el.setAttribute("class", "tcpot-shape tcpot-tract");
      el.style.fill = row.autoPct === null ? "var(--surface-soft)" : heatColor(row.autoPct);
      attachTip(el, [`<strong>${row.label || "Secteur"}</strong>`, pctLabel(row.autoPct)], ringCentroid(row.rings));
      svg.append(el);
    });

    // 3) limites des municipalités/arrondissements en repérage (trait seulement)
    unites.forEach((row) => {
      const el = document.createElementNS(ns, "path");
      el.setAttribute("d", pathOf(row.rings));
      el.setAttribute("class", "tcpot-outline");
      svg.append(el);
    });

    // 4) métro : liseré blanc + trait à la couleur officielle de chaque ligne,
    // puis stations (non interactif — les infobulles des secteurs restent actives).
    if (source.metro) {
      const segsPath = (segs) =>
        segs.map((seg) => "M" + seg.map(([x, y]) => `${x} ${y}`).join("L")).join(" ");
      source.metro.lines.forEach((line) => {
        const casing = document.createElementNS(ns, "path");
        casing.setAttribute("d", segsPath(line.segs));
        casing.setAttribute("class", "tcpot-metro-casing");
        svg.append(casing);
      });
      source.metro.lines.forEach((line) => {
        const el = document.createElementNS(ns, "path");
        el.setAttribute("d", segsPath(line.segs));
        el.setAttribute("class", "tcpot-metro-line");
        el.style.stroke = line.colour;
        if (line.dashed) {
          el.setAttribute("stroke-dasharray", "7 6");
        }
        const lineTitle = document.createElementNS(ns, "title");
        lineTitle.textContent = line.name;
        el.append(lineTitle);
        svg.append(el);
      });
      source.metro.stations.forEach((station) => {
        const dot = document.createElementNS(ns, "circle");
        dot.setAttribute("cx", String(station.x));
        dot.setAttribute("cy", String(station.y));
        dot.setAttribute("r", "2.3");
        dot.setAttribute("class", "tcpot-metro-station");
        const stTitle = document.createElementNS(ns, "title");
        stTitle.textContent = station.name;
        dot.append(stTitle);
        svg.append(dot);
      });
    }

    // --- interactivité : zoom (molette, pincement, boutons) et déplacement ---
    const W = source.view.width;
    const H = source.view.height;
    // Sur écran étroit (mobile), cadre plus vertical : la carte remplit la
    // hauteur (aspect portrait) et se déplace latéralement d'un glissement —
    // le défilement vertical de la page reste au navigateur.
    const isNarrow =
      typeof window.matchMedia === "function" && window.matchMedia("(max-width: 760px)").matches;
    const ASPECT = isNarrow ? Math.max(H / W, 1.25) : H / W;
    const FIT_W = Math.min(W, H / ASPECT);
    const vb = { x: (W - FIT_W) / 2, y: 0, w: FIT_W, h: FIT_W * ASPECT };
    const MAX_ZOOM = 12;
    const applyView = () => {
      svg.setAttribute("viewBox", `${vb.x.toFixed(2)} ${vb.y.toFixed(2)} ${vb.w.toFixed(2)} ${vb.h.toFixed(2)}`);
      const zoomed = vb.w < FIT_W * 0.999;
      svg.classList.toggle("is-zoomed", zoomed);
      // à 1x, un doigt fait défiler la page; zoomé, il déplace la carte
      svg.style.touchAction = zoomed ? "none" : "pan-y";
      // la fenêtre ouverte suit son secteur pendant les pan/zoom
      if (activeAnchor && tip && !tip.hasAttribute("hidden")) {
        const inside =
          activeAnchor[0] >= vb.x && activeAnchor[0] <= vb.x + vb.w &&
          activeAnchor[1] >= vb.y && activeAnchor[1] <= vb.y + vb.h;
        if (!inside) {
          hideTip();
        } else {
          placeTipAtAnchor(activeAnchor);
          clearTimeout(tipTimer);
          tipTimer = setTimeout(hideTip, 3500);
        }
      }
    };
    const setView = (x, y, w) => {
      vb.w = Math.min(FIT_W, Math.max(W / MAX_ZOOM, w));
      vb.h = vb.w * ASPECT;
      vb.x = Math.min(Math.max(x, 0), W - vb.w);
      vb.y = Math.min(Math.max(y, 0), Math.max(0, H - vb.h));
      applyView();
    };
    const clientToSvg = (event) => {
      const rect = svg.getBoundingClientRect();
      return [
        vb.x + ((event.clientX - rect.left) / rect.width) * vb.w,
        vb.y + ((event.clientY - rect.top) / rect.height) * vb.h,
      ];
    };
    const zoomAt = (px, py, factor) => {
      const w = vb.w * factor;
      const clamped = Math.min(FIT_W, Math.max(W / MAX_ZOOM, w));
      const ratio = clamped / vb.w;
      setView(px - (px - vb.x) * ratio, py - (py - vb.y) * ratio, clamped);
    };
    svg.addEventListener(
      "wheel",
      (event) => {
        event.preventDefault();
        const [px, py] = clientToSvg(event);
        zoomAt(px, py, event.deltaY < 0 ? 1 / 1.2 : 1.2);
      },
      { passive: false },
    );
    svg.addEventListener("dblclick", (event) => {
      const [px, py] = clientToSvg(event);
      zoomAt(px, py, 0.5);
    });
    // glisser (souris ou doigt une fois zoomé) + pincement à deux doigts
    const pointers = new Map();
    let pinchDist = 0;
    svg.addEventListener("pointerdown", (event) => {
      pointers.set(event.pointerId, { last: [event.clientX, event.clientY], start: [event.clientX, event.clientY], panning: false });
      if (pointers.size === 2) {
        const [a, b] = [...pointers.values()];
        pinchDist = Math.hypot(a.last[0] - b.last[0], a.last[1] - b.last[1]);
      }
      if (svg.setPointerCapture) {
        try { svg.setPointerCapture(event.pointerId); } catch (error) { /* pointeur déjà relâché */ }
      }
    });
    svg.addEventListener("pointermove", (event) => {
      if (!pointers.has(event.pointerId)) return;
      const state = pointers.get(event.pointerId);
      const prev = state.last;
      state.last = [event.clientX, event.clientY];
      const rect = svg.getBoundingClientRect();
      if (pointers.size === 1) {
        // zone morte : un léger tremblement pendant un tap ne déplace pas la carte
        if (!state.panning && Math.hypot(event.clientX - state.start[0], event.clientY - state.start[1]) > 6) {
          state.panning = true;
        }
        const panOk =
          state.panning &&
          (event.pointerType === "mouse" ? event.buttons === 1 : vb.w < W * 0.999);
        if (panOk) {
          setView(
            vb.x - ((event.clientX - prev[0]) / rect.width) * vb.w,
            vb.y - ((event.clientY - prev[1]) / rect.height) * vb.h,
            vb.w,
          );
        }
      } else if (pointers.size === 2) {
        event.preventDefault();
        const [a, b] = [...pointers.values()];
        const dist = Math.hypot(a.last[0] - b.last[0], a.last[1] - b.last[1]);
        if (pinchDist > 0 && dist > 0) {
          const mid = { clientX: (a.last[0] + b.last[0]) / 2, clientY: (a.last[1] + b.last[1]) / 2 };
          const [px, py] = clientToSvg(mid);
          zoomAt(px, py, pinchDist / dist);
        }
        pinchDist = dist;
      }
    });
    const releasePointer = (event) => {
      const state = pointers.get(event.pointerId);
      // tap tactile (aucun déplacement) : infobulle ancrée sur le secteur sous le
      // doigt — indépendant du click émulé et du retargeting de la capture.
      if (event.pointerType === "touch" && state && !state.panning && pointers.size === 1) {
        let shape = null;
        try {
          const target = document.elementFromPoint(event.clientX, event.clientY);
          shape = target && target.closest ? target.closest(".tcpot-shape") : null;
        } catch (error) { /* environnement sans elementFromPoint */ }
        if (!shape && event.target && event.target.closest) {
          shape = event.target.closest(".tcpot-shape");
        }
        if (shape && shape._tipData) showAnchored(shape._tipData);
      }
      pointers.delete(event.pointerId);
      if (pointers.size < 2) pinchDist = 0;
    };
    svg.addEventListener("pointerup", releasePointer);
    svg.addEventListener("pointercancel", releasePointer);
    // boutons + / − / réinitialiser
    if (tipHost && !tipHost.querySelector(".tcpot-zoom")) {
      const controls = document.createElement("div");
      controls.className = "tcpot-zoom";
      [
        ["+", "Zoomer", () => zoomAt(vb.x + vb.w / 2, vb.y + vb.h / 2, 1 / 1.5)],
        ["−", "Dézoomer", () => zoomAt(vb.x + vb.w / 2, vb.y + vb.h / 2, 1.5)],
        ["⟲", "Réinitialiser la vue", () => setView((W - FIT_W) / 2, 0, FIT_W)],
      ].forEach(([labelText, ariaLabel, onClick]) => {
        const button = document.createElement("button");
        button.type = "button";
        button.textContent = labelText;
        button.setAttribute("aria-label", ariaLabel);
        button.addEventListener("click", onClick);
        controls.append(button);
      });
      tipHost.append(controls);
    }
    applyView();
    // recadrer si l'orientation/la largeur d'écran change de catégorie
    if (typeof window.matchMedia === "function") {
      const mq = window.matchMedia("(max-width: 760px)");
      if (mq.addEventListener) {
        mq.addEventListener("change", () => renderCommuteMap({ data: source, svg: svgSel, legend: legendSel }));
      }
    }

    const legend = $(legendSel);
    if (legend) {
      const stops = Array.from({ length: 11 }, (_, i) => heatColor(MIN + ((MAX - MIN) * i) / 10)).join(", ");
      legend.innerHTML = `
        <span>${MIN} %</span>
        <span class="tcpot-legend-bar" style="background: linear-gradient(90deg, ${stops})"></span>
        <span>${MAX} %+ en auto</span>`;
    }

  }

  // URL de la page isolée d'une fiche (partageable sur les réseaux sociaux).
  function ficheStandaloneUrl(slug) {
    return `fiche-${slug}.html`;
  }

  // Composeur de fiches. Doit s'exécuter AVANT les moteurs de rendu
  // (graphiques/animations) pour qu'ils trouvent leurs conteneurs.
  //  - [data-fiche-page]   : page agrégée (manifeste registry.pages) ; une fiche
  //                          par bloc, chacune avec une barre de partage propre.
  //  - [data-fiche-single] : page isolée d'une seule fiche, partageable telle
  //                          quelle (en-tête bâti à partir de fiche.share).
  function composeFichePages() {
    const registry = window.OBS_FICHES;
    if (!registry) {
      return;
    }

    const makeHero = ({ eyebrow, title, intro, backlink }) => {
      const hero = document.createElement("section");
      hero.className = "dashboard-shell transport-hero";
      const column = document.createElement("div");
      column.className = "intro-column";
      const eyebrowEl = document.createElement("p");
      eyebrowEl.className = "eyebrow";
      eyebrowEl.textContent = eyebrow || "";
      const titleEl = document.createElement("h1");
      titleEl.textContent = title || "";
      const leadEl = document.createElement("p");
      leadEl.className = "lead";
      leadEl.textContent = intro || "";
      column.append(eyebrowEl, titleEl, leadEl);
      if (backlink && backlink.href) {
        const link = document.createElement("a");
        link.className = "fiche-context-link";
        link.href = backlink.href;
        link.textContent = backlink.label || "Voir dans le contexte";
        column.append(link);
      }
      hero.append(column);
      return hero;
    };

    const makeFiche = (id, { withToolbar }) => {
      const fiche = registry.fiches && registry.fiches[id];
      if (!fiche) {
        return null;
      }
      const article = document.createElement("article");
      article.className = "fiche";
      article.setAttribute("data-fiche", id);
      const share = fiche.share;
      if (withToolbar && share) {
        const slug = share.slug || id;
        const toolbar = document.createElement("div");
        toolbar.className = "fiche-toolbar";
        const button = document.createElement("button");
        button.type = "button";
        button.className = "fiche-share";
        button.setAttribute("data-share", "");
        button.dataset.shareUrl = ficheStandaloneUrl(slug);
        button.dataset.shareTitle = share.title || document.title;
        button.dataset.shareText = share.description || "";
        button.innerHTML =
          '<svg viewBox="0 0 24 24" width="15" height="15" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><path d="M8.59 13.51l6.83 3.98M15.41 6.51l-6.82 3.98"/></svg><span>Partager la fiche</span>';
        toolbar.append(button);
        article.append(toolbar);
      }
      // markup de confiance, défini dans fiches.js (aucune entrée utilisateur).
      article.insertAdjacentHTML("beforeend", fiche.markup);
      return article;
    };

    const aggregateHost = document.querySelector("[data-fiche-page]");
    if (aggregateHost) {
      const page =
        registry.pages && registry.pages[aggregateHost.getAttribute("data-fiche-page")];
      if (page) {
        aggregateHost.append(makeHero(page));
        const band = document.createElement("section");
        band.className = "content-band fiche-band";
        (page.fiches || []).forEach((id) => {
          const article = makeFiche(id, { withToolbar: true });
          if (article) {
            band.append(article);
          }
        });
        aggregateHost.append(band);
      }
    }

    const singleHost = document.querySelector("[data-fiche-single]");
    if (singleHost) {
      const id = singleHost.getAttribute("data-fiche-single");
      const fiche = registry.fiches && registry.fiches[id];
      const share = fiche && fiche.share;
      if (share) {
        singleHost.append(
          makeHero({
            eyebrow: share.eyebrow,
            title: share.title,
            intro: share.description,
            backlink: share.parent
              ? { href: share.parent, label: "Voir cette fiche dans son contexte" }
              : null,
          })
        );
        const band = document.createElement("section");
        band.className = "content-band fiche-band fiche-band-single";
        const article = makeFiche(id, { withToolbar: false });
        if (article) {
          band.append(article);
        }
        singleHost.append(band);
      }
    }
  }

  // Compteurs animés du hero de l'accueil. Le HTML contient déjà la valeur
  // finale (sans JS, rien ne bouge) ; on anime seulement si le mouvement est accepté.
  function initKpiCounters() {
    const counters = document.querySelectorAll("[data-count-to]");
    if (!counters.length || window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      return;
    }
    const render = (el, value) => {
      const decimals = Number(el.dataset.countDecimals || 0);
      el.textContent = value.toLocaleString("fr-CA", {
        minimumFractionDigits: decimals,
        maximumFractionDigits: decimals,
      }) + (el.dataset.countSuffix || "");
    };
    const animate = (el) => {
      const target = Number(el.dataset.countTo);
      const from = Number(el.dataset.countFrom || 0);
      const duration = 1100;
      let start = null;
      const step = (now) => {
        if (start === null) {
          start = now;
        }
        const progress = Math.min(1, (now - start) / duration);
        const eased = 1 - Math.pow(1 - progress, 3);
        render(el, from + (target - from) * eased);
        if (progress < 1) {
          requestAnimationFrame(step);
        }
      };
      requestAnimationFrame(step);
    };
    const observer = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          observer.unobserve(entry.target);
          animate(entry.target);
        }
      });
    }, { threshold: 0.4 });
    counters.forEach((el) => {
      render(el, Number(el.dataset.countFrom || 0));
      observer.observe(el);
    });
  }

  composeFichePages();
  applyUiDataOverrides();
  applyUiPresentationOverrides();
  initNavigation();
  initOverview();
  initStationMap();
  initCharts();
  initCoverage();
  initAnimations();
  initPedestrians();
  initQuebecEcoCompteur();
  initTransitPotential();
  initKpiCounters();
  applyUiPresentationOverrides();
})();

// Partage natif (Web Share API) avec repli copier-le-lien — aucun module tiers, aucune connexion.
(() => {
  const buttons = document.querySelectorAll("[data-share]");
  if (!buttons.length) return;

  let toast;
  let toastTimer;
  const showToast = (message) => {
    if (!toast) {
      toast = document.createElement("div");
      toast.className = "share-toast";
      toast.setAttribute("role", "status");
      document.body.appendChild(toast);
    }
    toast.textContent = message;
    void toast.offsetWidth;
    toast.classList.add("is-visible");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toast.classList.remove("is-visible"), 2200);
  };

  // Données de partage : par défaut la page courante ; si le bouton porte des
  // attributs data-share-* (boutons par fiche), on partage la fiche isolée.
  const shareData = (button) => {
    const dataset = (button && button.dataset) || {};
    const canonical = document.querySelector('link[rel="canonical"]');
    const description = document.querySelector('meta[name="description"]');
    const pageUrl = canonical ? canonical.href : location.href;
    const url = dataset.shareUrl ? new URL(dataset.shareUrl, pageUrl).href : pageUrl;
    return {
      title: dataset.shareTitle || document.title,
      text: dataset.shareText || (description ? description.content : ""),
      url,
      isFiche: Boolean(dataset.shareUrl),
    };
  };

  const copyLink = async (url, isFiche) => {
    try {
      if (navigator.clipboard && navigator.clipboard.writeText) {
        await navigator.clipboard.writeText(url);
      } else {
        const field = document.createElement("textarea");
        field.value = url;
        field.style.position = "fixed";
        field.style.opacity = "0";
        document.body.appendChild(field);
        field.select();
        document.execCommand("copy");
        document.body.removeChild(field);
      }
      showToast(isFiche ? "Lien de la fiche copié" : "Lien de la page copié");
    } catch (error) {
      showToast("Copie impossible");
    }
  };

  buttons.forEach((button) => {
    button.addEventListener("click", async () => {
      const data = shareData(button);
      const payload = { title: data.title, text: data.text, url: data.url };
      if (navigator.share) {
        try {
          await navigator.share(payload);
        } catch (error) {
          if (error && error.name === "AbortError") return;
          copyLink(data.url, data.isFiche);
        }
      } else {
        copyLink(data.url, data.isFiche);
      }
    });
  });
})();

// Sections participatives — rendu des contributions tierces validées (data/contributions.js).
// Le DOM est construit via textContent : aucun HTML provenant des données n'est injecté.
(() => {
  const list = document.getElementById("contributions-list");
  if (!list) return;

  const contributions = Array.isArray(window.OBS_CONTRIBUTIONS)
    ? window.OBS_CONTRIBUTIONS
    : [];

  const PAGE_LABELS = {
    velo: "Vélo",
    pietons: "Piétons",
    automobile: "Automobile",
    general: "Général",
  };

  const el = (tag, className, text) => {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = text;
    return node;
  };

  if (!contributions.length) {
    const empty = el("p", "contributions-empty");
    empty.textContent =
      "Aucune contribution publiée pour le moment. Soyez la première personne à en proposer une.";
    list.appendChild(empty);
    return;
  }

  const frParts = (contribution) => {
    const parts = [`Par ${contribution.auteur}`];
    if (contribution.date) parts.push(contribution.date);
    if (contribution.licence) parts.push(contribution.licence);
    parts.push(PAGE_LABELS[contribution.page] || "Général");
    return parts.join(" · ");
  };

  contributions.forEach((contribution) => {
    const section = el("section", "content-band contribution-band");
    section.dataset.contribPage = contribution.page || "general";
    const headingId = `contrib-${contribution.slug}`;
    section.setAttribute("aria-labelledby", headingId);

    const heading = el("div", "section-heading");
    const eyebrow = el("p", "eyebrow");
    eyebrow.appendChild(el("span", "contribution-badge", "Contribution"));
    eyebrow.appendChild(document.createTextNode(` ${contribution.eyebrow}`));
    heading.appendChild(eyebrow);
    const title = el("h2", null, contribution.titre);
    title.id = headingId;
    heading.appendChild(title);
    section.appendChild(heading);

    section.appendChild(el("p", "contribution-meta", frParts(contribution)));

    if (contribution.resume) {
      section.appendChild(el("p", "lead", contribution.resume));
    }

    (contribution.paragraphes || []).forEach((paragraph) => {
      section.appendChild(el("p", "contribution-text", paragraph));
    });

    const indicateurs = contribution.indicateurs || [];
    if (indicateurs.length) {
      const grid = el("div", "metric-grid");
      grid.setAttribute("aria-label", "Indicateurs de la contribution");
      indicateurs.forEach((indicateur) => {
        const card = el("article", "metric-card");
        card.appendChild(el("span", null, indicateur.label));
        card.appendChild(el("strong", null, indicateur.valeur));
        if (indicateur.note) card.appendChild(el("small", null, indicateur.note));
        grid.appendChild(card);
      });
      section.appendChild(grid);
    }

    const tableau = contribution.tableau;
    if (tableau && Array.isArray(tableau.colonnes) && Array.isArray(tableau.lignes)) {
      const wrap = el("div", "table-wrap");
      if (tableau.titre) wrap.appendChild(el("h3", null, tableau.titre));
      const table = el("table");
      const thead = el("thead");
      const headRow = el("tr");
      tableau.colonnes.forEach((column) => headRow.appendChild(el("th", null, column)));
      thead.appendChild(headRow);
      table.appendChild(thead);
      const tbody = el("tbody");
      tableau.lignes.forEach((row) => {
        const tr = el("tr");
        row.forEach((cell) => tr.appendChild(el("td", null, String(cell))));
        tbody.appendChild(tr);
      });
      table.appendChild(tbody);
      wrap.appendChild(table);
      section.appendChild(wrap);
    }

    if (contribution.methodo) {
      const methodo = el("p", "contribution-methodo");
      methodo.appendChild(el("strong", null, "Méthode : "));
      methodo.appendChild(document.createTextNode(contribution.methodo));
      section.appendChild(methodo);
    }

    const sources = contribution.sources || [];
    if (sources.length) {
      const wrap = el("div", "contribution-sources");
      wrap.appendChild(el("h3", null, sources.length > 1 ? "Sources" : "Source"));
      const ul = el("ul");
      sources.forEach((source) => {
        const li = el("li");
        const link = el("a", null, source.label);
        // url validée à la compilation (^https?://) — sûr à poser en href.
        link.href = source.url;
        link.target = "_blank";
        link.rel = "noopener noreferrer";
        li.appendChild(link);
        ul.appendChild(li);
      });
      wrap.appendChild(ul);
      section.appendChild(wrap);
    }

    list.appendChild(section);
  });
})();
