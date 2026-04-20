const passport = require('passport');
const GoogleStrategy = require('passport-google-oauth20').Strategy;
const User = require('../models/user.Model');
const Role = require('../models/role.Model');

passport.use(new GoogleStrategy({
    clientID: process.env.GOOGLE_CLIENT_ID,
    clientSecret: process.env.GOOGLE_CLIENT_SECRET,
    callbackURL: process.env.GOOGLE_CALLBACK_URL
  },
  async (accessToken, refreshToken, profile, done) => {
    try {
      // Chercher si l'utilisateur existe déjà
      let user = await User.findOne({ email: profile.emails[0].value }).populate('role');

      if (!user) {
        // Trouver le rôle Employee par défaut
        let employeeRole = await Role.findOne({ nom: 'Employee' });

        // Créer le nouvel utilisateur
        user = await User.create({
          nom: profile.name.familyName || profile.displayName,
          prenom: profile.name.givenName || '',
          email: profile.emails[0].value,
          password: 'google-oauth',
          imageProfile: profile.photos[0]?.value || '',
          role: employeeRole?._id || null,
          isActive: true,
          googleId: profile.id
        });

        user = await User.findById(user._id).populate('role');
      }

      return done(null, user);
    } catch (err) {
      return done(err, null);
    }
  }
));

passport.serializeUser((user, done) => done(null, user._id));
passport.deserializeUser(async (id, done) => {
  const user = await User.findById(id).populate('role');
  done(null, user);
});

module.exports = passport;