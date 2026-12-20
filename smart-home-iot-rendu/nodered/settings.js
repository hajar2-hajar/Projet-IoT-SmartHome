// Utilitaire pour chiffrer les mots de passe
const bcrypt = require("/usr/src/node-red/node_modules/bcryptjs");

module.exports = {
    flowFile: "flows.json",
    uiPort: process.env.PORT || 1880,

    // clé qui chiffre les identifiants enregistrés dans les flux (lue dans .env)
    credentialSecret: process.env.NODERED_CREDENTIAL_SECRET,

    // l'éditeur exige un identifiant et un mot de passe (lus dans .env)
    adminAuth: {
        type: "credentials",
        users: [{
            username: process.env.NODERED_USER,
            password: bcrypt.hashSync(process.env.NODERED_PASSWORD, 8),
            permissions: "*"
        }]
    },

    // le dashboard exige lui aussi un identifiant et un mot de passe (lus dans .env)
    httpNodeAuth: {
        user: process.env.DASHBOARD_USER,
        pass: bcrypt.hashSync(process.env.DASHBOARD_PASSWORD, 8)
    },

    logging: {
        console: { level: "info", metrics: false, audit: false }
    }
};