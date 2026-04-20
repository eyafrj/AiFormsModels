const mongoose = require('mongoose');
const bcrypt = require('bcryptjs');

const MONGO_URI = 'mongodb://localhost:27017/eyaBd';
const NEW_PASSWORD = 'SuperAdmin2025!';

async function resetSuperAdminPassword() {
    await mongoose.connect(MONGO_URI);
    console.log('Connecté à MongoDB');

    const User = require('./backend/models/user.Model');
    const Role = require('./backend/models/role.Model');

    const superAdminRole = await Role.findOne({ nom: { $regex: /^superadmin$/i } });
    if (!superAdminRole) {
        console.log('❌ Rôle SuperAdmin non trouvé');
        process.exit(1);
    }

    const superAdmin = await User.findOne({ role: superAdminRole._id });
    if (!superAdmin) {
        console.log('❌ SuperAdmin non trouvé');
        process.exit(1);
    }

    superAdmin.password = await bcrypt.hash(NEW_PASSWORD, 10);
    await superAdmin.save();

    console.log(`✅ Mot de passe réinitialisé pour : ${superAdmin.email}`);
    console.log(`🔑 Nouveau mot de passe : ${NEW_PASSWORD}`);
    process.exit(0);
}

resetSuperAdminPassword().catch(err => {
    console.error(err);
    process.exit(1);
});
