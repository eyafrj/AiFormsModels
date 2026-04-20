const Role=require('../models/role.Model');
const User=require('../models/user.Model');
const {sendMail}=require('../utils/sendEmail');

const roleController={};

roleController.createRole=async(req , res)=>{
    try{
        const{nom, description}=req.body;

        const existingRole=await Role.findOne({nom});
        if(existingRole){
            return res.status(400).json({message: "Role existe déja"})
        }
        const newRole= new Role({nom, description});
        await newRole.save();
        res.status(201).json({message:"Role crée avec succes !"})
    }catch(error){
        res.status(500).json({message:"Erreur lors de creation de role"});
    }
    
};

roleController.getAllRoles = async (req, res) => {
    try {
        const roles = await Role.find({ nom: { $not: /^superadmin$/i } });
        res.status(200).json(roles);
    } catch (error) {
        res.status(500).json({ message: "Erreur serveur" });
    }
};

// update existing role
roleController.updateRole = async (req, res) => {
    try {
        const { id } = req.params;
        const { nom, description } = req.body;

        const role = await Role.findById(id);
        if (!role) return res.status(404).json({ message: "Rôle non trouvé." });

        role.nom = nom || role.nom;
        role.description = description || role.description;
        await role.save();

        res.status(200).json({ message: "Rôle mis à jour avec succès." });
    } catch (error) {
        res.status(500).json({ message: "Erreur lors de la mise à jour du rôle." });
    }
};

// delete a role
roleController.deleteRole = async (req, res) => {
    try {
        const { id } = req.params;
        const role = await Role.findById(id);
        if (!role) return res.status(404).json({ message: "Rôle non trouvé." });

        await Role.findByIdAndDelete(id);
        res.status(200).json({ message: "Rôle supprimé." });
    } catch (error) {
        res.status(500).json({ message: "Erreur lors de la suppression du rôle." });
    }
};

roleController.assignRole = async (req, res) => {
    try {
        const { userId, roleId } = req.body;

        if (!userId || !roleId) {
            return res.status(400).json({ message: "userId et roleId sont requis." });
        }

        const user = await User.findById(userId);
        if (!user) {
            return res.status(404).json({ message: "Utilisateur non trouvé." });
        }

        // Bloquer si le rôle cible est SuperAdmin
        const superAdminRole = await Role.findOne({ nom: { $regex: /^superadmin$/i } });
        if (superAdminRole && String(roleId) === String(superAdminRole._id)) {
            return res.status(403).json({ message: "Impossible d'assigner le rôle SuperAdmin." });
        }

        const role = await Role.findById(roleId);
        if (!role) {
            return res.status(404).json({ message: "Rôle non trouvé." });
        }

        user.role = roleId;
        user.isActive = true;
        await user.save();

        const subject = '✅ Votre compte AiForms est activé !';
        const content = `
<!DOCTYPE html>
<html>
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
</head>
<body style="margin:0; padding:0; background-color:#f0f7ff; font-family:'Segoe UI', Arial, sans-serif;">

  <table width="100%" cellpadding="0" cellspacing="0" style="background-color:#f0f7ff; padding: 40px 20px;">
    <tr>
      <td align="center">
        <table width="600" cellpadding="0" cellspacing="0" style="background-color:#ffffff; border-radius:20px; overflow:hidden; box-shadow: 0 10px 30px rgba(0,0,0,0.08);">
          
          <!-- HEADER avec logo -->
          <tr>
            <td style="background: linear-gradient(135deg, #1e40af, #3b82f6); padding: 35px 40px; text-align:center;">
              <table cellpadding="0" cellspacing="0" style="margin: 0 auto;">
                <tr>
                  <td>
                    <div style="display:inline-flex; align-items:center; gap:12px;">
                      <div style="width:40px; height:40px; background:linear-gradient(135deg,#f59e0b,#ffffff); border-radius:10px; display:inline-block; vertical-align:middle;"></div>
                      <span style="color:#ffffff; font-size:26px; font-weight:800; vertical-align:middle; margin-left:10px;">AiForms</span>
                    </div>
                  </td>
                </tr>
              </table>
              <p style="color:rgba(255,255,255,0.8); font-size:13px; margin:10px 0 0;">Plateforme d'intelligence RH</p>
            </td>
          </tr>

          <!-- BADGE SUCCÈS -->
          <tr>
            <td style="padding: 40px 40px 0; text-align:center;">
              <div style="width:70px; height:70px; background:linear-gradient(135deg,#10b981,#059669); border-radius:50%; margin:0 auto 20px; display:flex; align-items:center; justify-content:center;">
                <span style="font-size:32px; line-height:70px;">✅</span>
              </div>
              <h1 style="color:#1e293b; font-size:24px; font-weight:800; margin:0 0 10px;">Compte activé avec succès !</h1>
              <p style="color:#64748b; font-size:15px; margin:0;">Bienvenue sur la plateforme AiForms</p>
            </td>
          </tr>

          <!-- CONTENU PRINCIPAL -->
          <tr>
            <td style="padding: 30px 40px;">
              <p style="color:#475569; font-size:15px; line-height:1.6; margin:0 0 20px;">
                Bonjour <strong style="color:#1e293b;">${user.prenom} ${user.nom}</strong>,
              </p>
              <p style="color:#475569; font-size:15px; line-height:1.6; margin:0 0 25px;">
                Nous avons le plaisir de vous informer que votre compte a été <strong style="color:#10b981;">activé</strong> par l'administration. Vous pouvez désormais accéder à toutes les fonctionnalités de la plateforme.
              </p>

              <!-- CARTE RÔLE -->
              <table width="100%" cellpadding="0" cellspacing="0" style="background:linear-gradient(135deg,#eff6ff,#e0f2fe); border-radius:14px; border:1px solid #bfdbfe; margin-bottom:25px;">
                <tr>
                  <td style="padding:20px 25px;">
                    <p style="color:#64748b; font-size:12px; font-weight:700; text-transform:uppercase; letter-spacing:1px; margin:0 0 8px;">Votre rôle assigné</p>
                    <p style="color:#1e40af; font-size:20px; font-weight:800; margin:0;">
                      🛡️ ${role.nom}
                    </p>
                  </td>
                </tr>
              </table>

              <!-- INFOS COMPTE -->
              <table width="100%" cellpadding="0" cellspacing="0" style="background:#f8fafc; border-radius:14px; border:1px solid #e2e8f0; margin-bottom:25px;">
                <tr>
                  <td style="padding:20px 25px;">
                    <p style="color:#64748b; font-size:12px; font-weight:700; text-transform:uppercase; letter-spacing:1px; margin:0 0 15px;">Informations de connexion</p>
                    <table width="100%" cellpadding="0" cellspacing="0">
                      <tr>
                        <td style="padding:6px 0; color:#64748b; font-size:14px;">📧 Email</td>
                        <td style="padding:6px 0; color:#1e293b; font-size:14px; font-weight:600; text-align:right;">${user.email}</td>
                      </tr>
                      <tr>
                        <td style="padding:6px 0; color:#64748b; font-size:14px;">👤 Nom complet</td>
                        <td style="padding:6px 0; color:#1e293b; font-size:14px; font-weight:600; text-align:right;">${user.prenom} ${user.nom}</td>
                      </tr>
                      <tr>
                        <td style="padding:6px 0; color:#64748b; font-size:14px;">🟢 Statut</td>
                        <td style="padding:6px 0; text-align:right;">
                          <span style="background:#dcfce7; color:#16a34a; padding:3px 10px; border-radius:20px; font-size:12px; font-weight:700;">Actif</span>
                        </td>
                      </tr>
                    </table>
                  </td>
                </tr>
              </table>

              <!-- BOUTON -->
              <table width="100%" cellpadding="0" cellspacing="0">
                <tr>
                  <td align="center">
                    <a href="http://localhost:4200/#/login"
                       style="display:inline-block; background:linear-gradient(135deg,#3b82f6,#1e40af); color:#ffffff; text-decoration:none; padding:15px 40px; border-radius:50px; font-size:15px; font-weight:700; box-shadow:0 8px 20px rgba(37,99,235,0.3);">
                      🚀 Accéder à la plateforme
                    </a>
                  </td>
                </tr>
              </table>
            </td>
          </tr>

          <!-- FOOTER -->
          <tr>
            <td style="background:#f8fafc; padding:25px 40px; border-top:1px solid #e2e8f0; text-align:center;">
              <p style="color:#94a3b8; font-size:12px; margin:0 0 8px;">
                Cet email a été envoyé automatiquement par <strong>AiForms</strong>.
              </p>
              <p style="color:#94a3b8; font-size:12px; margin:0;">
                🔒 Données sécurisées &nbsp;|&nbsp; ✔️ RGPD &nbsp;|&nbsp; 
                <a href="#" style="color:#3b82f6; text-decoration:none;">Support</a>
              </p>
            </td>
          </tr>

        </table>
      </td>
    </tr>
  </table>

</body>
</html>
        `;

        try {
            sendMail(user.email, subject, content, true);
        } catch (emailError) {
            console.log('Email non envoyé mais rôle assigné');
        }

        res.status(200).json({
            message: "Rôle assigné avec succès et compte activé.",
            user: {
                id: user._id,
                nom: user.nom,
                prenom: user.prenom,
                email: user.email,
                role: role.nom,
                isActive: user.isActive
            }
        });

    } catch (error) {
        console.error("Erreur lors de l'assignation du rôle:", error);
        res.status(500).json({ message: "Erreur lors de l'assignation." });
    }
};



module.exports=roleController;