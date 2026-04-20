require('dotenv').config();
const mongoose = require('mongoose');

mongoose.connect(process.env.MONGO_URI).then(async () => {
  console.log('✅ MongoDB connecté');
  
  const { createNotification } = require('./controllers/notification.Controller');
  
  await createNotification({
    type: 'NEW_USER',          // ← type valide
    title: 'Test notification',
    message: 'Test message',
    triggeredBy: null,
    metadata: {}
  });

  console.log('🔥 Test terminé');
  process.exit(0);
});