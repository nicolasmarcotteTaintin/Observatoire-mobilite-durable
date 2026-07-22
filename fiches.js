// Registre des fiches réutilisables et des pages qui les agrègent.
// Une fiche = une unité d'analyse autonome, définie ICI une seule fois (son markup).
// Une page agrégée déclare la liste des fiches à composer (voir le composeur dans app.js,
// qui injecte ces fiches dans tout élément portant [data-fiche-page]).
window.OBS_FICHES = {
  fiches: {
    // --- Québec : comptage réel (Eco-Counter), tous les cyclistes ---
    "compteurs-quebec": {
      // Métadonnées de partage : alimentent la page isolée (en-tête de fiche),
      // les balises Open Graph et l'image OG générée pour cette fiche.
      share: {
        slug: "compteurs-quebec",
        page: "velo",
        eyebrow: "Vélo à Québec · Comptage réel",
        title: "À Québec, le vélo se compte en millions de passages, hiver compris",
        description:
          "Comptages réels Eco-Counter : tous les cyclistes (vélos personnels comme àVélo) sur le réseau de compteurs permanents de la Ville de Québec, agrégés par mois.",
        parent: "velo-quebec.html#comptage-quebec",
      },
      markup: `
        <section id="comptage-quebec" class="city-module" aria-labelledby="qcec-title">
          <div class="section-heading">
            <p class="eyebrow">Comptage réel · Eco-Counter</p>
            <h4 id="qcec-title">À Québec, le vélo se compte en millions de passages, hiver compris</h4>
            <p class="section-sub">Passages vélo sur le réseau de compteurs permanents</p>
          </div>
          <div class="method-note">
            <p>
              Ces chiffres comptent <strong>tous les cyclistes</strong> qui passent devant les compteurs permanents de la Ville de Québec — vélos personnels comme àVélo —, pas seulement les trajets du vélopartage. Ce sont des <strong>comptages réels</strong> (tableau de bord public Eco-Counter), agrégés par mois, à distinguer des séries àVélo calibrées présentées plus bas.
            </p>
          </div>

          <div id="qcecStats" class="qcec-stats"></div>

          <figure class="chart-panel">
            <div class="qcec-chart-wrap">
              <svg id="qcecMonthlyChart" viewBox="0 0 760 360" role="img" aria-labelledby="qcecMonthlyTitle qcecMonthlyDesc"></svg>
            </div>
            <figcaption id="qcecMonthlyCaption">Passages vélo par mois — réseau de compteurs permanents de la Ville de Québec.</figcaption>
          </figure>

          <div class="qcec-growth">
            <div class="section-heading">
              <p class="eyebrow">Croissance · à saison égale</p>
              <h5 id="qcec-growth-title">Des écarts marqués d'un compteur à l'autre, à saison égale</h5>
              <p class="section-sub">Évolution par compteur depuis l'entrée en service</p>
            </div>
            <p id="qcecGrowthNote" class="method-note"></p>
            <div id="qcecGrowthBars" class="annual-bars" aria-labelledby="qcec-growth-title"></div>
          </div>

          <p class="qcec-source">
            Source : <a href="https://villedequebec.eco-counter.com/" target="_blank" rel="noopener noreferrer">Ville de Québec — tableau de bord vélo Eco-Counter</a> (compteurs permanents, données mensuelles publiques).
          </p>
        </section>`,
    },

    // --- Québec : àVélo (vélopartage du RTC, séries calibrées + simulation de flux) ---
    "avelo-quebec": {
      share: {
        slug: "avelo-quebec",
        page: "velo",
        eyebrow: "Vélo à Québec · àVélo",
        title: "àVélo : chaque saison dépasse la précédente",
        description:
          "Séries calibrées du vélopartage àVélo (RTC) à Québec : moyenne mobile sur 15 jours, volumes par année et simulation de flux à partir des stations publiques.",
        parent: "velo-quebec.html#tendance-quebec",
      },
      markup: `
        <section id="tendance-quebec" class="city-module" aria-labelledby="avelo-seasonal-title">
          <div class="section-heading">
            <p class="eyebrow">àVélo · Saisonnalité</p>
            <h4 id="avelo-seasonal-title">Chaque saison àVélo dépasse la précédente</h4>
            <p class="section-sub">Comparaison des moyennes glissantes sur 15 jours</p>
          </div>
          <div class="method-note">
            <p>
              Les courbes àVélo sont des séries calibrées, pas un historique quotidien brut comme BIXI. Elles combinent les repères publics du RTC, les scénarios de journées typiques et une saisonnalité lissée; la moyenne mobile de 15 jours sert à comparer les saisons sans surinterpréter les variations quotidiennes simulées.
            </p>
          </div>

          <div class="trend-layout">
            <figure class="chart-panel seasonal-chart-panel seasonal-chart-panel-standalone">
              <div id="aveloSeasonalYearFilters" class="chart-tabs" role="group" aria-label="Séries affichées dans la moyenne mobile àVélo"></div>
              <div class="seasonal-chart-wrap">
                <svg id="aveloSeasonalRollingChart" viewBox="0 0 900 430" role="img" aria-label="Moyenne mobile de 15 jours des trajets àVélo calibrés"></svg>
              </div>
              <figcaption id="aveloSeasonalChartCaption">Moyenne mobile sur 15 jours àVélo, séries 2024, 2025 et 2026 à date.</figcaption>
            </figure>

            <aside class="annual-panel" aria-labelledby="avelo-annual-title">
              <h4 id="avelo-annual-title">De 185 000 à près de 1,3 million de trajets en trois saisons</h4>
              <p class="section-sub">Volumes par année</p>
              <div id="aveloAnnualBars" class="annual-bars"></div>
            </aside>
          </div>
        </section>

        <section id="flux-quebec" class="city-module animation-module" aria-labelledby="quebec-animation-title">
          <div class="section-heading">
            <p class="eyebrow">àVélo · Simulations calibrées</p>
            <h4 id="quebec-animation-title">Une journée typique simulée : environ 10 000 trajets sur 221 stations</h4>
            <p class="section-sub">Simulation de flux</p>
          </div>
          <div class="method-note">
            <p>
              Ces cartes àVélo ne montrent pas des trajets observés individuellement. Elles simulent des flux plausibles à partir des stations publiques, des volumes publiés par le RTC et de scénarios calibrés.
            </p>
          </div>

          <div class="animation-layout" data-animation-city="quebec">
            <aside class="animation-side">
              <div class="animation-tabs" role="tablist" aria-label="Animations Québec"></div>
              <dl class="animation-stats">
                <div>
                  <dt>Simulés</dt>
                  <dd data-animation-rendered>--</dd>
                </div>
                <div>
                  <dt>Heure de pointe</dt>
                  <dd data-animation-peak>--</dd>
                </div>
                <div>
                  <dt>Durée moyenne</dt>
                  <dd data-animation-duration>--</dd>
                </div>
              </dl>
              <p class="animation-description" data-animation-description>--</p>
              <a class="open-link" data-animation-open href="assets/animations/avelo_particules_journee_typique.html?retour=../../velo-quebec.html%23flux-quebec" target="_blank" rel="noreferrer">Ouvrir la vue complète</a>
            </aside>

            <div class="frame-shell">
              <div class="frame-placeholder">
                <strong data-frame-title>àVélo Québec</strong>
                <button type="button" data-load-animation>Charger la carte</button>
              </div>
              <iframe data-animation-frame title="Simulation de flux àVélo à Québec" loading="lazy"></iframe>
            </div>
          </div>
        </section>`,
    },
    // --- CMM : potentiel non réalisé de transport en commun (carte de chaleur) ---
    "potentiel-tc-montreal": {
      share: {
        slug: "potentiel-tc-montreal",
        page: "transit",
        eyebrow: "Transport en commun · Grand Montréal",
        title: "La navette en auto, secteur par secteur",
        description:
          "Part des travailleurs se déplaçant en auto (Recensement 2021), cartographiée à la granularité la plus fine publiée : les secteurs de recensement de la région de Montréal.",
        parent: "transport-commun.html#potentiel-tc",
      },
      markup: `
        <section id="potentiel-tc" class="city-module" aria-labelledby="tcpot-title">
          <div class="section-heading">
            <p class="eyebrow">Carte de chaleur · Grand Montréal</p>
            <h4 id="tcpot-title">Quelle part des travailleurs va au travail en auto?</h4>
          </div>
          <div class="method-note">
            <p>
              La carte montre la <strong>part des travailleurs se déplaçant en auto, camion ou fourgonnette</strong> (Recensement 2021) à la granularité la plus fine publiée : les <strong>secteurs de recensement</strong> (675 secteurs). L'emprise couvre Laval au nord et, au sud, Longueuil, Brossard et Saint-Lambert; les limites des municipalités et des arrondissements sont tracées en repérage, et le réseau du métro (lignes et stations) est superposé. Plus une zone est <strong>chaude</strong>, plus la dépendance à l'auto y est forte — et plus le potentiel du transport en commun y est grand.
            </p>
          </div>

          <div class="tcpot-layout">
            <figure class="chart-panel tcpot-map-panel">
              <div class="tcpot-map-wrap">
                <svg id="tcPotentialMap" viewBox="0 0 940 620" role="img" aria-labelledby="tcPotentialMapTitle tcPotentialMapDesc"></svg>
              </div>
              <div id="tcPotentialLegend" class="tcpot-legend" aria-hidden="true"></div>
              <figcaption id="tcPotentialCaption">Indice de potentiel non réalisé de transport en commun, par arrondissement de Montréal.</figcaption>
            </figure>

          </div>

          <p class="qcec-source">
            Sources : navette en auto, Recensement 2021 (profils des secteurs de recensement et des subdivisions, Statistique Canada); limites des secteurs, fichier des limites cartographiques 2021 (Statistique Canada); limites municipales et tracé du métro, <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener noreferrer">OpenStreetMap</a> (ODbL); population, <a href="https://www.donneesquebec.ca/recherche/dataset/repertoire-des-municipalites-du-quebec" target="_blank" rel="noopener noreferrer">répertoire des municipalités (MAMH)</a>.
          </p>
        </section>`,
    },
    // --- Québec : navette en auto par secteur de recensement ---
    "navette-auto-quebec": {
      share: {
        slug: "navette-auto-quebec",
        page: "transit",
        eyebrow: "Transport en commun · Québec",
        title: "La navette en auto à Québec, secteur par secteur",
        description:
          "Part des travailleurs se déplaçant en auto (Recensement 2021) à Québec et Lévis, cartographiée à la granularité la plus fine publiée : les secteurs de recensement.",
        parent: "transport-commun.html#navette-quebec",
      },
      markup: `
        <section id="navette-quebec" class="city-module" aria-labelledby="tcpotqc-title">
          <div class="section-heading">
            <p class="eyebrow">Carte de chaleur · Québec et Lévis</p>
            <h4 id="tcpotqc-title">À Québec aussi, quelle part des travailleurs va au travail en auto?</h4>
          </div>
          <div class="method-note">
            <p>
              Même méthode que la carte du Grand Montréal : la <strong>part des travailleurs se déplaçant en auto, camion ou fourgonnette</strong> (Recensement 2021) par <strong>secteur de recensement</strong> (176 secteurs). L'emprise couvre la ville de Québec (6 arrondissements), Lévis (3 arrondissements), L'Ancienne-Lorette, Saint-Augustin-de-Desmaures et Wendake; les limites des arrondissements sont tracées en repérage. Molette, pincement ou boutons pour zoomer; cliquez un secteur pour son pourcentage.
            </p>
          </div>

          <div class="tcpot-layout">
            <figure class="chart-panel tcpot-map-panel">
              <div class="tcpot-map-wrap">
                <svg id="tcPotentialMapQc" viewBox="0 0 960 940" role="img" aria-labelledby="tcPotentialMapQcTitle tcPotentialMapQcDesc"></svg>
              </div>
              <div id="tcPotentialLegendQc" class="tcpot-legend" aria-hidden="true"></div>
              <figcaption id="tcPotentialCaptionQc">Part de la navette en auto par secteur de recensement, Québec et Lévis.</figcaption>
            </figure>
          </div>

          <p class="qcec-source">
            Sources : navette en auto, Recensement 2021 (profil des secteurs de recensement, Statistique Canada); limites des secteurs, fichier des limites cartographiques 2021 (Statistique Canada); limites des arrondissements et municipalités, <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener noreferrer">OpenStreetMap</a> (ODbL).
          </p>
        </section>`,
    },
  },

  pages: {
    "transport-commun": {
      eyebrow: "Grand Montréal",
      title: "Transport en commun",
      intro:
        "Premier volet transport en commun de l'Observatoire : la part des travailleurs qui vont au travail en auto, cartographiée secteur de recensement par secteur de recensement — là où elle est élevée, le potentiel du transport en commun reste à réaliser.",
      fiches: ["potentiel-tc-montreal", "navette-auto-quebec"],
    },
    "velo-quebec": {
      eyebrow: "Québec",
      title: "Vélo à Québec",
      intro:
        "Deux mesures complémentaires du vélo à Québec : le comptage réel de tous les cyclistes par le réseau de compteurs permanents (Eco-Counter), et le service de vélopartage àVélo (séries calibrées).",
      fiches: ["compteurs-quebec", "avelo-quebec"],
    },
  },
};
