import { useState } from "react";
import { getAppVersion } from "../../utils/runtimeConfig";
import { ContactForm } from "./ContactForm";
import { TermsModal } from "./TermsModal";

export function Footer() {
  const [termsOpen, setTermsOpen] = useState(false);
  const [contactOpen, setContactOpen] = useState(false);
  const version = getAppVersion();

  return (
    <>
      <footer className="border-t border-amber-100 bg-white py-4">
        <div className="mx-auto flex max-w-7xl flex-col gap-3 px-4 sm:flex-row sm:items-center sm:justify-between sm:px-6 lg:px-8">
          <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:gap-4">
            <button
              onClick={() => setTermsOpen(true)}
              className="text-left text-sm text-gray-500 hover:text-gray-700 hover:underline"
            >
              Conditions d'utilisation
            </button>
            <button
              onClick={() => setContactOpen(true)}
              className="text-left text-sm text-gray-500 hover:text-gray-700 hover:underline"
            >
              Contactez-nous
            </button>
          </div>
          {version && <p className="text-sm text-gray-400">Version {version}</p>}
        </div>
      </footer>

      <TermsModal isOpen={termsOpen} onClose={() => setTermsOpen(false)} />
      <ContactForm isOpen={contactOpen} onClose={() => setContactOpen(false)} />
    </>
  );
}
