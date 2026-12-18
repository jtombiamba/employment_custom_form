import { useState } from "react";
import { submitContact } from "../../api/contact";
import { extractApiError } from "../../utils/errors";
import { useToast } from "./useToast";

export function ContactForm({ isOpen, onClose }: { isOpen: boolean; onClose: () => void }) {
  const { success, error: showError } = useToast();
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [subject, setSubject] = useState("");
  const [message, setMessage] = useState("");
  const [sending, setSending] = useState(false);
  const [sent, setSent] = useState(false);

  if (!isOpen) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSending(true);
    try {
      await submitContact({
        name: name.trim(),
        email: email.trim(),
        subject: subject.trim(),
        message: message.trim(),
      });
      setSent(true);
      success("Message envoyé");
    } catch (err) {
      showError(extractApiError(err).message);
    } finally {
      setSending(false);
    }
  };

  const handleClose = () => {
    setName("");
    setEmail("");
    setSubject("");
    setMessage("");
    setSent(false);
    onClose();
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4"
      role="dialog"
      aria-modal="true"
      aria-label="Contactez-nous"
    >
      <div className="relative w-full max-w-md rounded-3xl bg-white p-6 shadow-xl">
        <button
          onClick={handleClose}
          aria-label="Fermer"
          className="absolute right-3 top-3 text-2xl leading-none text-gray-400 hover:text-gray-600"
        >
          &times;
        </button>

        <h2 className="mb-4 text-xl font-bold text-gray-900">Contactez-nous</h2>

        {sent ? (
          <div className="py-4 text-center">
            <p className="mb-1 font-semibold text-emerald-600">Message envoyé</p>
            <p className="mb-4 text-sm text-gray-600">
              Merci de nous avoir contactés. Nous vous répondrons dès que possible.
            </p>
            <button
              onClick={handleClose}
              className="rounded-full bg-[#8ECAE6] px-4 py-2 text-sm font-semibold text-gray-900 hover:bg-[#7bb8d4]"
            >
              Fermer
            </button>
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="space-y-3">
            <div>
              <label htmlFor="contact-name" className="block text-sm font-medium text-gray-700">
                Nom
              </label>
              <input
                id="contact-name"
                type="text"
                value={name}
                onChange={(e) => setName(e.target.value)}
                className="mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 text-sm shadow-sm focus:border-amber-500 focus:outline-none focus:ring-1 focus:ring-amber-500"
                required
              />
            </div>
            <div>
              <label htmlFor="contact-email" className="block text-sm font-medium text-gray-700">
                E-mail
              </label>
              <input
                id="contact-email"
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 text-sm shadow-sm focus:border-amber-500 focus:outline-none focus:ring-1 focus:ring-amber-500"
                required
              />
            </div>
            <div>
              <label htmlFor="contact-subject" className="block text-sm font-medium text-gray-700">
                Sujet
              </label>
              <input
                id="contact-subject"
                type="text"
                value={subject}
                onChange={(e) => setSubject(e.target.value)}
                className="mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 text-sm shadow-sm focus:border-amber-500 focus:outline-none focus:ring-1 focus:ring-amber-500"
                required
              />
            </div>
            <div>
              <label htmlFor="contact-message" className="block text-sm font-medium text-gray-700">
                Message
              </label>
              <textarea
                id="contact-message"
                value={message}
                onChange={(e) => setMessage(e.target.value)}
                rows={4}
                className="mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 text-sm shadow-sm focus:border-amber-500 focus:outline-none focus:ring-1 focus:ring-amber-500"
                required
              />
            </div>
            <button
              type="submit"
              disabled={sending}
              className="w-full rounded-full bg-[#FF8C7A] py-2 text-sm font-semibold text-white hover:bg-[#f57b68] disabled:opacity-50"
            >
              {sending ? "Envoi…" : "Envoyer"}
            </button>
          </form>
        )}
      </div>
    </div>
  );
}
