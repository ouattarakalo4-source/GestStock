// Configuration dynamique : part de app.json et l'ajuste selon la variante de build.
// APP_VARIANT=preview (profil EAS « preview ») : APK de test qui parle à un serveur local en HTTP.
// Les builds de production n'autorisent que HTTPS.
module.exports = ({ config }) => {
  const preview = process.env.APP_VARIANT === 'preview';
  return {
    ...config,
    name: preview ? 'GestStock (test)' : config.name,
    extra: { ...config.extra, variant: preview ? 'preview' : 'production' },
    android: {
      ...config.android,
      package: preview ? 'ci.geststock.app.preview' : config.android.package,
    },
    plugins: [
      ...config.plugins,
      ['expo-build-properties', { android: { usesCleartextTraffic: preview } }],
    ],
  };
};
