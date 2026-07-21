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
        title: "Passages vélo sur les compteurs permanents de Québec",
        description:
          "Comptages réels Eco-Counter : tous les cyclistes (vélos personnels comme àVélo) sur le réseau de compteurs permanents de la Ville de Québec, agrégés par mois.",
        parent: "velo-quebec.html#comptage-quebec",
      },
      markup: `
        <section id="comptage-quebec" class="city-module" aria-labelledby="qcec-title">
          <div class="section-heading">
            <p class="eyebrow">Comptage réel · Eco-Counter</p>
            <h4 id="qcec-title">Passages vélo sur le réseau de compteurs permanents</h4>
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
              <h5 id="qcec-growth-title">Évolution par compteur depuis l'entrée en service</h5>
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
        title: "àVélo : saisonnalité et simulation de flux du vélopartage",
        description:
          "Séries calibrées du vélopartage àVélo (RTC) à Québec : moyenne mobile sur 15 jours, volumes par année et simulation de flux à partir des stations publiques.",
        parent: "velo-quebec.html#tendance-quebec",
      },
      markup: `
        <section id="tendance-quebec" class="city-module" aria-labelledby="avelo-seasonal-title">
          <div class="section-heading">
            <p class="eyebrow">àVélo · Saisonnalité</p>
            <h4 id="avelo-seasonal-title">Comparaison des moyennes glissantes sur 15 jours</h4>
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
              <h4 id="avelo-annual-title">Volumes par année</h4>
              <div id="aveloAnnualBars" class="annual-bars"></div>
            </aside>
          </div>
        </section>

        <section id="flux-quebec" class="city-module animation-module" aria-labelledby="quebec-animation-title">
          <div class="section-heading">
            <p class="eyebrow">àVélo · Simulations calibrées</p>
            <h4 id="quebec-animation-title">Simulation de flux</h4>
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
        title: "Potentiel non réalisé de transport en commun",
        description:
          "Carte de chaleur de la Communauté métropolitaine de Montréal (Montréal et Longueuil par arrondissement) combinant motorisation, faible desserte — métro, REM, gares et bus — et revenu médian. Chaque paramètre peut être retiré de l'indice.",
        parent: "transport-commun.html#potentiel-tc",
      },
      markup: `
        <section id="potentiel-tc" class="city-module" aria-labelledby="tcpot-title">
          <div class="section-heading">
            <p class="eyebrow">Carte de chaleur · Communauté métropolitaine de Montréal</p>
            <h4 id="tcpot-title">Où le transport en commun a-t-il le plus de potentiel non réalisé?</h4>
          </div>
          <div class="method-note">
            <p>
              L'indice couvre les 82 municipalités de la CMM — Montréal et Longueuil détaillées par arrondissement — et combine trois paramètres : <strong>autos par habitant</strong> (véhicules de promenade SAAQ 2022 par municipalité; arrondissements montréalais : estimations publiées), <strong>faible desserte</strong> (arrêts de bus, stations de métro, <strong>stations du REM</strong> et gares recensés dans OpenStreetMap, croisés à la superficie et à la population) et <strong>revenu médian des ménages</strong> (Recensement 2021; plus le revenu est bas, plus la carte est chaude). Chaque paramètre peut être retiré de l'indice ci-dessous. Plus une zone est <strong>chaude</strong>, plus le potentiel d'amélioration du transport en commun y est grand.
            </p>
          </div>

          <div id="tcPotentialParams" class="chart-tabs tcpot-params" role="group" aria-label="Paramètres de l'indice"></div>

          <div class="tcpot-layout">
            <figure class="chart-panel tcpot-map-panel">
              <div class="tcpot-map-wrap">
                <svg id="tcPotentialMap" viewBox="0 0 940 620" role="img" aria-labelledby="tcpotMapTitle tcpotMapDesc"></svg>
              </div>
              <div id="tcPotentialLegend" class="tcpot-legend" aria-hidden="true"></div>
              <figcaption id="tcPotentialCaption">Indice de potentiel non réalisé de transport en commun, par arrondissement de Montréal.</figcaption>
            </figure>

            <aside class="annual-panel tcpot-ranking-panel" aria-labelledby="tcpot-ranking-title">
              <h4 id="tcpot-ranking-title">Zones les plus chaudes</h4>
              <div id="tcPotentialRanking" class="annual-bars"></div>
            </aside>
          </div>

          <p class="qcec-source">
            Sources : géométrie et desserte (métro, REM, gares, bus) <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener noreferrer">OpenStreetMap</a> (ODbL, juillet 2026); population, <a href="https://www.donneesquebec.ca/recherche/dataset/repertoire-des-municipalites-du-quebec" target="_blank" rel="noopener noreferrer">répertoire des municipalités (MAMH)</a>; revenu médian des ménages 2020, Recensement 2021 (profil des subdivisions); véhicules autos et camions légers, <a href="https://www.donneesquebec.ca/recherche/dataset/vehicules-en-circulation" target="_blank" rel="noopener noreferrer">SAAQ 2022</a>. Arrondissements de Montréal : revenu et motorisation issus des profils publiés (approximations).
          </p>
        </section>`,
    },
  },

  pages: {
    "transport-commun": {
      eyebrow: "Grand Montréal",
      title: "Transport en commun",
      intro:
        "Premier volet transport en commun de l'Observatoire : une carte de chaleur du potentiel non réalisé dans la Communauté métropolitaine de Montréal, construite à partir de la motorisation, de la desserte actuelle (métro, REM, gares et bus) et du revenu médian.",
      fiches: ["potentiel-tc-montreal"],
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
