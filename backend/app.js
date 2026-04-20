const express = require('express');
const cors    = require('cors');
const path    = require('path');
const app     = express();

app.use(cors());
app.use(express.json());
app.use('/uploads', express.static(path.join(__dirname, 'uploads')));

const passport = require('./midellware/passport');
app.use(passport.initialize());

app.use('/api/users',         require('./routes/user.Routes'));
app.use('/api/roles',         require('./routes/role.Routes'));
app.use('/api/notifications',  require('./routes/notification.Routes'));

try {
  app.use('/api/conges',        require('./routes/Conge.Routes'));
  console.log('✅ /api/conges OK');
} catch(e) { console.log('❌ conges:', e.message); }

try {
  app.use('/api/autorisations', require('./routes/autorisation.Routes'));
  app.use('/api/autorisation', require('./routes/autorisation.Routes'));
  console.log('✅ /api/autorisations OK');
  console.log('✅ /api/autorisation OK');
} catch(e) { console.log('❌ autorisations:', e.message); }

try {
  app.use('/api/reclamations',  require('./routes/reclamation.Routes'));
  console.log('✅ /api/reclamations OK');
} catch(e) { console.log('❌ reclamations:', e.message); }

try {
  app.use('/api/evaluation', require('./routes/evaluation.Routes'));
  console.log('✅ /api/evaluation OK');
} catch(e) { console.log('❌ evaluation:', e.message); }

try {
  app.use('/api/enquetes', require('./routes/enquete.Routes'));
  console.log('✅ /api/enquetes OK');
} catch(e) { console.log('❌ enquetes:', e.message); }

try {
  app.use('/api/reponses', require('./routes/reponse.Routes'));
  console.log('✅ /api/reponses OK');
} catch(e) { console.log('❌ reponses:', e.message); }
module.exports = app;