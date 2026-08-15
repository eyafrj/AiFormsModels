const express = require('express');
const router = express.Router();

const userController = require('../controllers/User.Controller');
const authenticateToken = require('../midellware/auth').protect;
const uploadImage = require('../midellware/multer');
const passport = require('../midellware/passport');
const jwt = require('jsonwebtoken');
//login
router.post('/login', userController.login);

// register admin — réservé au super admin
router.post('/register/admin', authenticateToken, require('../midellware/auth').authorize('superadmin'), uploadImage.single('imageProfile'), userController.registerAdmin);

// register employee
router.post('/register/employee', uploadImage.single('imageProfile'), userController.registerEmployee);

router.post('/register/manager', uploadImage.single('imageProfile'), userController.registerManager);

// Admin consulte la liste des employés
router.get('/employees', authenticateToken, userController.getEmployees);

router.post('/forgot-password', userController.forgotPassword);
router.post('/reset-password', userController.resetPassword);
router.get('/stats',  authenticateToken, require('../midellware/auth').authorize('superadmin'), userController.getPlatformStats);
router.get('/all', authenticateToken, userController.getAllUsers);

router.delete('/:id', authenticateToken, userController.deleteUser);
router.get('/:id',    authenticateToken, userController.getUserById);
router.put('/:id',    authenticateToken, uploadImage.single('imageProfile'), userController.updateUser);


//token
//route proteges
router.get('/profile', authenticateToken, (req, res) => {
    res.json({
        message: "Accès autorisé ✅",
        user: req.user
    });
});



// ✅ Route Google Login
router.get('/auth/google',
  passport.authenticate('google', { scope: ['profile', 'email'] })
);

// ✅ Callback Google
router.get('/auth/google/callback',
  passport.authenticate('google', { session: false, failureRedirect: 'http://localhost:4200/#/login?error=google' }),
  (req, res) => {
    const user = req.user;

    const token = jwt.sign(
      {
        userId: user._id,
        role: user.role?.nom?.toLowerCase()
      },
      process.env.JWT_SECRET,
      { expiresIn: '24h' }
    );

    // ✅ Redirige vers le frontend avec le token
    res.redirect(`http://localhost:4200/#/auth/google/success?token=${token}&user=${encodeURIComponent(JSON.stringify({
      id: user._id,
      nom: user.nom,
      prenom: user.prenom,
      email: user.email,
      role: user.role?.nom,
      imageProfile: user.imageProfile
    }))}`);
  }
);

module.exports = router;