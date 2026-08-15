//methode register emplo admin

//insc , conn
const User = require('../models/user.Model');
const Employee = require('../models/employee.Model');
const Admin = require('../models/admin.Model');
const Role = require('../models/role.Model');
const jwt = require('jsonwebtoken');
const { sendMail } = require('../utils/sendEmail');
const { createNotification } = require('./notification.Controller');

const bcrypt = require('bcryptjs');
const crypto = require('crypto');
const axios = require('axios');
const uploadImage= require('../midellware/multer');
const userController ={};


userController.registerAdmin = async (req, res) => {
  try {
    const { nom, prenom, email, password, adresse, phone } = req.body;

    // vérifier si l'email existe déjà
    const existingUser = await User.findOne({ email });
    if (existingUser)
      return res.status(400).json({ message: "Email déjà utilisé" });

    // hash du mot de passe
    const hashedPassword = await bcrypt.hash(password, 10);
    // Gestion de l'image de profil
        let imageProfile = '';
        if (req.file) {
            imageProfile = 'http://localhost:4500/uploads/' + req.file.filename;
        }

    // créer user
    const newUser = await User.create({
      nom,
      prenom,
      email,
      password: hashedPassword,
      adresse,
      phone,
      imageProfile
      
      // role: null 
    });

    // Find or create Admin role
    let adminRole = await Role.findOne({ nom: 'Admin' });
    if (!adminRole) {
      adminRole = await Role.create({ nom: 'Admin', description: 'Administrator role' });
    }
    newUser.role = adminRole._id;
    newUser.isActive = true;
    await newUser.save();

    // créer admin lié au user
    await Admin.create({
      utilisateur: newUser._id
    });
  await createNotification({
  type: 'NEW_USER',
  title: 'Nouvel administrateur créé',
  message: `${prenom} ${nom} (${email}) vient de rejoindre la plateforme en tant qu'Admin.`,
  triggeredBy: newUser._id,
  metadata: { role: 'Admin', email }
});
    res.status(201).json({
      message: "Admin créé avec succès",
      user: newUser
    });
    

  } catch (error) {
    res.status(500).json({ error: error.message });
  }
};




userController.registerEmployee = async (req, res) => {
  try {
    const { nom, prenom, email, password, adresse, phone,
      salaire, typeContrat, service, departement, poste,
      dateDebutPoste, performance, tauxObjectifs, heuresSup, soldeConges } = req.body;

    const existingUser = await User.findOne({ email });
    if (existingUser)
      return res.status(400).json({ message: "Email deja utilise" });

    const hashedPassword = await bcrypt.hash(password, 10);
    let imageProfile = '';
    if (req.file) {
      imageProfile = 'http://localhost:4500/uploads/' + req.file.filename;
    }

    const newUser = await User.create({
      nom, prenom, email, password: hashedPassword, adresse, phone, imageProfile
    });

    const newEmployee = await Employee.create({
      utilisateur:     newUser._id,
      salaire,         typeContrat, service, departement, poste,
      dateDebutPoste:  dateDebutPoste  || Date.now(),
      performance:     performance     || 3,
      tauxObjectifs:   tauxObjectifs   || 90,
      heuresSup:       heuresSup       || false,
      soldeConges:     soldeConges     || 0
    });

    console.log('>>> createNotification pour:', nom, prenom);

    await createNotification({
      type: 'NEW_USER',
      title: 'Nouvel employe cree',
      message: nom + ' ' + prenom + ' (' + email + ') vient de rejoindre la plateforme.',
      triggeredBy: newUser._id,
      metadata: { role: 'Employee', email }
    });

    console.log('>>> Notification creee !');

    res.status(201).json({ message: "Employe cree avec succes", employee: newEmployee });

  } catch (error) {
    console.log('>>> ERREUR registerEmployee:', error.message);
    res.status(500).json({ error: error.message });
  }
};
const Manager = require('../models/manager.Model'); // ← ajoute en haut

userController.registerManager = async (req, res) => {
  try {
    const {
      nom, prenom, email, password, adresse, phone,
      departement, niveauHierarchique, budgetGere, objectifs
    } = req.body;

    // vérifier email
    const existingUser = await User.findOne({ email });
    if (existingUser)
      return res.status(400).json({ message: "Email déjà utilisé" });

    // hash mot de passe
    const hashedPassword = await bcrypt.hash(password, 10);

    // Gestion de l'image de profil
    let imageProfile = '';
    if (req.file) {
      imageProfile = 'http://localhost:4500/uploads/' + req.file.filename;
    }

    // créer user
    const newUser = await User.create({
      nom, prenom, email,
      password: hashedPassword,
      adresse, phone, imageProfile
    });

    // Assigner le rôle Manager
    let managerRole = await Role.findOne({ nom: 'Manager' });
    if (!managerRole) {
      managerRole = await Role.create({ nom: 'Manager', description: 'Manager role' });
    }
    newUser.role = managerRole._id;
    newUser.isActive = true;
    await newUser.save();

    // créer manager lié au user
    const newManager = await Manager.create({
      utilisateur: newUser._id,
      departement,
      niveauHierarchique,
      budgetGere: budgetGere || 0,
      objectifs
    });
    // Après la création de newManager
await createNotification({
  type: 'NEW_USER',
  title: 'Nouveau manager créé',
  message: `${prenom} ${nom} (${email}) vient de rejoindre la plateforme en tant que Manager.`,
  triggeredBy: newUser._id,
  metadata: { role: 'Manager', email }
});

    res.status(201).json({
      message: "Manager créé avec succès",
      manager: newManager
    });

  } catch (error) {
    res.status(500).json({ error: error.message });
  }
};



userController.login = async (req, res) => {
  try {
    const { email, password, captchaToken } = req.body;

    // ✅ Vérifier captcha
    if (!captchaToken) {
      return res.status(400).json({ message: "Captcha manquant ❌" });
    }

    const captchaVerify = await axios.post(
      'https://www.google.com/recaptcha/api/siteverify',
      null,
      {
        params: {
          secret: process.env.RECAPTCHA_SECRET,
          response: captchaToken
        }
      }
    );

    if (!captchaVerify.data.success) {
      return res.status(400).json({ message: "Captcha invalide ❌" });
    }

    // ✅ Vérifier email
    const user = await User.findOne({ email }).populate('role');
    if (!user) {
      return res.status(404).json({ message: "Email introuvable" });
    }

    // ✅ Vérifier mot de passe
    const isPasswordValid = await bcrypt.compare(password, user.password);
    if (!isPasswordValid) {
      return res.status(401).json({ message: "Mot de passe incorrect" });
    }

    // ✅ Générer token JWT
    const token = jwt.sign(
      {
        userId: user._id,
        role: user.role?.nom?.toLowerCase()
      },
      process.env.JWT_SECRET,
      { expiresIn: '24h' }
    );

    res.status(200).json({
      message: "Connexion réussie !",
      token,
      user: {
        id: user._id,
        nom: user.nom,
        prenom: user.prenom,
        email: user.email,
        role: user.role?.nom,
        imageProfile: user.imageProfile
      }
    });

  } catch (error) {
    res.status(500).json({ error: error.message });
  }
};


userController.getEmployees = async (req, res) => {
    try {
        const employees = await User.find({ isActive: false })
            .populate('role');
        res.status(200).json(employees);
    } catch (error) {
        res.status(500).json({ message: "Erreur serveur" });
    }
};


userController.getAllUsers = async (req, res) => {
  try {
    const role = req.user.role?.toLowerCase();
    let users;

    if (role === 'superadmin') {
      // Super admin voit tout le monde
      users = await User.find().populate('role').select('-password');
    } else {
      // Admin ne voit pas les autres admins ni les super admins
      const adminRoles = await Role.find({ nom: { $in: ['Admin', 'SuperAdmin'] } }).select('_id');
      const adminRoleIds = adminRoles.map(r => r._id);
      users = await User.find({ role: { $nin: adminRoleIds } }).populate('role').select('-password');
    }

    res.status(200).json(users);
  } catch (error) {
    res.status(500).json({ message: "Erreur serveur" });
  }
};




// Forgot Password
userController.forgotPassword = async (req, res) => {
    try {
        const { email } = req.body;

        const user = await User.findOne({ email });
        if (!user) {
            return res.status(404).json({ message: "Email introuvable." });
        }

        // Générer le token
        const token = crypto.randomBytes(32).toString('hex');
        user.resetPasswordToken = token;
        user.resetTokenExpiry = Date.now() + 3600000; // 1 heure
        await user.save();

        // Envoyer l'email
        const resetLink = `http://localhost:4200/#/reset-password?token=${token}`;
        const subject = 'Réinitialisation de votre mot de passe';
        const content = `Bonjour ${user.prenom},

Cliquez sur ce lien pour réinitialiser votre mot de passe :

${resetLink}

Ce lien expire dans 1 heure.

Si vous n'avez pas demandé cette réinitialisation, ignorez cet email.`;

        sendMail(user.email, subject, content, false);

        res.status(200).json({ message: "Email envoyé avec succès !" });

    } catch (error) {
        res.status(500).json({ message: "Erreur serveur." });
    }
};

// Reset Password
userController.resetPassword = async (req, res) => {
    try {
        const { token, newPassword } = req.body;

        const user = await User.findOne({
            resetPasswordToken: token,
            resetTokenExpiry: { $gt: Date.now() }
        });

        if (!user) {
            return res.status(400).json({ message: "Token invalide ou expiré." });
        }

        // Changer le mot de passe
        user.password = await bcrypt.hash(newPassword, 10);
        user.resetPasswordToken = null;
        user.resetTokenExpiry = null;
        await user.save();

        res.status(200).json({ message: "Mot de passe réinitialisé avec succès !" });

    } catch (error) {
        res.status(500).json({ message: "Erreur serveur." });
    }
};

userController.deleteUser = async (req, res) => {
  try {
    const user = await User.findById(req.params.id).populate('role');
    if (!user) return res.status(404).json({ message: "Utilisateur non trouvé" });

    if (user.role?.nom?.toLowerCase() === 'superadmin') {
      return res.status(403).json({ message: "Impossible de supprimer le SuperAdmin." });
    }

    await User.findByIdAndDelete(req.params.id);
    res.status(200).json({ message: "Utilisateur supprimé avec succès" });
  } catch (error) {
    res.status(500).json({ message: "Erreur serveur" });
  }
};

userController.getUserById = async (req, res) => {
  try {
    const user = await User.findById(req.params.id).populate('role').select('-password');
    if (!user) return res.status(404).json({ message: "Utilisateur non trouvé" });
    res.status(200).json(user);
  } catch (error) {
    res.status(500).json({ message: "Erreur serveur" });
  }
};

userController.updateUser = async (req, res) => {
  try {
    const { nom, prenom, adresse, phone } = req.body;
    const updateData = { nom, prenom, adresse, phone };

    if (req.file) {
      updateData.imageProfile = 'http://localhost:4500/uploads/' + req.file.filename;
    }

    const user = await User.findByIdAndUpdate(req.params.id, updateData, { returnDocument: 'after' }).select('-password');
    res.status(200).json({ message: "Profil mis à jour", user });
  } catch (error) {
    res.status(500).json({ message: "Erreur serveur" });
  }
};

userController.getPlatformStats = async (req, res) => {
  try {
    const roles = await Role.find({ nom: { $in: ['Admin', 'Manager', 'Employee'] } }).select('_id nom');
    const roleMap = {};
    roles.forEach(r => { roleMap[r.nom.toLowerCase()] = r._id; });

    const [nbAdmins, nbManagers, nbEmployees, nbActifs, nbInactifs] = await Promise.all([
      User.countDocuments({ role: roleMap['admin'] }),
      User.countDocuments({ role: roleMap['manager'] }),
      User.countDocuments({ role: roleMap['employee'] }),
      User.countDocuments({ isActive: true }),
      User.countDocuments({ isActive: false })
    ]);

    res.status(200).json({ nbAdmins, nbManagers, nbEmployees, nbActifs, nbInactifs });
  } catch (error) {
    res.status(500).json({ message: "Erreur serveur" });
  }
};

module.exports=userController 

