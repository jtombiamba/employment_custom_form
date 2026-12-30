const SECTIONS: { title: string; body: string[] }[] = [
  {
    title: "Génération par intelligence artificielle",
    body: [
      "Les défis des quêtes sont générés par une intelligence artificielle à partir du niveau, de la matière et du thème que vous indiquez. Le contenu produit est ensuite révisable et modifiable librement avant publication.",
    ],
  },
  {
    title: "Reconnaissance d'écriture par intelligence artificielle",
    body: [
      "Pour les défis « ardoise d'écriture » et « dictée », la photo de l'écriture manuscrite de l'enfant est envoyée à un service d'intelligence artificielle afin de reconnaître la réponse et de la corriger automatiquement.",
    ],
  },
  {
    title: "Données stockées et informations sensibles",
    body: [
      "Votre compte parent : adresse e-mail, prénom, nom et solde de crédits.",
      "Le profil de chaque enfant : uniquement son prénom (aucune date de naissance, aucun mot de passe, aucune connexion).",
      "Les résultats : scores, réponses, tentatives et temps passé sur chaque défi.",
      "Les photos d'écriture manuscrite ne sont conservées que si le stockage est activé (désactivé par défaut).",
      "Les journaux d'utilisation de l'IA (nombre de caractères ou de « tokens ») sont conservés à des fins de facturation.",
    ],
  },
  {
    title: "Comment le prénom des enfants est stocké",
    body: [
      "Le prénom de l'enfant est enregistré en clair dans votre espace parent, sans aucune autre donnée d'identification. Il n'est jamais rendu public : seuls le parent qui a créé le profil et les résultats de ses propres quêtes y ont accès. Lorsque vous supprimez un enfant, son profil est désactivé tout en conservant l'historique des résultats.",
    ],
  },
  {
    title: "Fournisseurs d'IA",
    body: [
      "Les capacités d'intelligence artificielle (génération de texte, reconnaissance d'image et synthèse vocale) sont fournies par des prestataires tiers : Qwen (DashScope) et Google Gemini. La synthèse vocale peut transiter par OpenRouter, un intermédiaire de routage qui relaie les demandes vers Google Gemini. Les données nécessaires à chaque demande (texte à générer, image à reconnaître, texte à lire à voix haute) sont transmises à ces prestataires le temps du traitement.",
    ],
  },
  {
    title: "Utilisation des crédits par défi",
    body: [
      "Les crédits sont consommés de la façon suivante, approximativement. La narration audio est facturée selon la durée audio générée et non par défi : plus un texte à lire à voix haute est long, plus de crédits sont consommés.",
    ],
  },
];

const CREDIT_ROWS: [string, string][] = [
  ["Création d'une quête", "1 crédit"],
  ["Génération des défis (IA texte)", "1 crédit minimum (~500 tokens par crédit)"],
  ["Reconnaissance d'écriture (IA vision)", "1 crédit par essai (ardoise / dictée uniquement)"],
  ["Narration audio (IA voix)", "selon la durée audio générée (~25 tokens/seconde)"],
  ["Clavier numérique / choix multiple", "0 crédit (aucune IA)"],
  ["Recharge", "100 crédits, une fois par 24 h"],
];

export function TermsModal({ isOpen, onClose }: { isOpen: boolean; onClose: () => void }) {
  if (!isOpen) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4"
      role="dialog"
      aria-modal="true"
      aria-label="Conditions d'utilisation"
    >
      <div className="relative max-h-[80vh] w-full max-w-lg overflow-y-auto rounded-3xl bg-white p-6 shadow-xl">
        <button
          onClick={onClose}
          aria-label="Fermer"
          className="absolute right-3 top-3 text-2xl leading-none text-gray-400 hover:text-gray-600"
        >
          &times;
        </button>

        <h2 className="mb-4 text-xl font-bold text-gray-900">Conditions d'utilisation</h2>

        {SECTIONS.map((section) => (
          <section key={section.title} className="mb-4">
            <h3 className="mb-1 font-semibold text-gray-900">{section.title}</h3>
            {section.body.map((paragraph) => (
              <p key={paragraph} className="text-sm text-gray-600">
                {paragraph}
              </p>
            ))}
            {section.title === "Utilisation des crédits par défi" && (
              <ul className="mt-2 space-y-1">
                {CREDIT_ROWS.map(([label, cost]) => (
                  <li key={label} className="flex justify-between gap-4 text-sm">
                    <span className="text-gray-700">{label}</span>
                    <span className="font-medium text-gray-900">{cost}</span>
                  </li>
                ))}
              </ul>
            )}
          </section>
        ))}

        <button
          onClick={onClose}
          className="mt-2 w-full rounded-full bg-[#FF8C7A] py-2 text-sm font-semibold text-white hover:bg-[#f57b68]"
        >
          Fermer
        </button>
      </div>
    </div>
  );
}
