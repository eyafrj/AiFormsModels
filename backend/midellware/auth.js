const jwt = require('jsonwebtoken');

// Middleware pour vérifier le token
const protect = (req, res, next) => {
    try {
        const authHeader = req.headers['authorization'] || req.headers['x-auth-token'];

        if (!authHeader) {
            return res.status(401).json({
                message: 'Authentification échouée : Aucun token fourni'
            });
        }

        // Extraire le token du format Bearer
        const token = authHeader.startsWith('Bearer ')
            ? authHeader.split(' ')[1]
            : authHeader;

        jwt.verify(token, process.env.JWT_SECRET, (err, decodedToken) => {

            if (err) {
                console.error('❌ Erreur lors de la vérification du token:', err.message);
                return res.status(401).json({
                    message: 'Authentification échouée : Token invalide ou expiré'
                });
            }

            console.log('✅ Token décodé:', decodedToken);

            // Ajouter les infos utilisateur dans la requête
            req.user = {
                id: decodedToken.userId,
                userId: decodedToken.userId,
                role: decodedToken.role?.toLowerCase()
            };

            next();
        });

    } catch (error) {
        console.error('❌ Erreur interne auth:', error.message);
        return res.status(500).json({
            message: 'Erreur interne d’authentification'
        });
    }
};


// Middleware pour vérifier les rôles
const authorize = (...roles) => {
    return (req, res, next) => {

        if (!req.user) {
            return res.status(401).json({
                message: "Utilisateur non authentifié"
            });
        }

        if (!roles.some(role => role.toLowerCase() === req.user.role?.toLowerCase())) {
            return res.status(403).json({
                message: "Accès refusé : rôle non autorisé"
            });
        }

        next();
    };
};


module.exports = {
    protect,
    authorize
};