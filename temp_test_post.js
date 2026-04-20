const http = require('http');
const data = JSON.stringify({
  typeAction: 'demission',
  anciennete_mois: 12,
  type_contrat: 'CDI',
  solde_conges: 25,
  performance: 3,
  taux_objectifs: 90,
  heures_sup: false,
  nb_absences: 0,
  nb_retards: 0,
  jours_absence: 0,
  faute_disciplinaire: false,
  nb_reclamations_actives: 0,
  formations_annee: 2,
  annees_sans_promotion: 1,
  niveau_poste: 'junior'
});

const options = {
  hostname: 'localhost',
  port: 4500,
  path: '/api/autorisations/test-ml',
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
    'Content-Length': Buffer.byteLength(data),
    'Authorization': 'Bearer test'
  }
};

const req = http.request(options, (res) => {
  let body = '';
  res.on('data', (chunk) => body += chunk);
  res.on('end', () => {
    console.log('STATUS', res.statusCode, res.statusMessage);
    console.log('HEADERS', res.headers);
    console.log('BODY', body);
  });
});

req.on('error', (err) => { console.error('REQUEST ERROR', err); });
req.write(data);
req.end();
