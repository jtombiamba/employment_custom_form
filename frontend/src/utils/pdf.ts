import { jsPDF } from "jspdf";
import html2canvas from "html2canvas";

/**
 * Generate a PDF from an HTML element using html2canvas + jsPDF.
 * Falls back to a simple text-based PDF if rendering fails.
 */
export async function generatePDFFromElement(
  element: HTMLElement,
  filename: string,
): Promise<void> {
  try {
    const canvas = await html2canvas(element, {
      scale: 2,
      useCORS: true,
      logging: false,
    });

    const imgData = canvas.toDataURL("image/png");
    const imgWidth = 210; // A4 width in mm
    const pageHeight = 297; // A4 height in mm
    const imgHeight = (canvas.height * imgWidth) / canvas.width;

    const pdf = new jsPDF("p", "mm", "a4");
    let heightLeft = imgHeight;
    let position = 0;

    pdf.addImage(imgData, "PNG", 0, position, imgWidth, imgHeight);
    heightLeft -= pageHeight;

    // Add additional pages if content is taller than A4
    while (heightLeft > 0) {
      position -= pageHeight;
      pdf.addPage();
      pdf.addImage(imgData, "PNG", 0, position, imgWidth, imgHeight);
      heightLeft -= pageHeight;
    }

    pdf.save(filename);
  } catch (err) {
    console.warn("html2canvas PDF generation failed, falling back to text PDF", err);
    fallbackTextPDF(element, filename);
  }
}

/**
 * Simple text-based PDF fallback: extracts text content and creates a basic PDF.
 */
function fallbackTextPDF(element: HTMLElement, filename: string): void {
  const pdf = new jsPDF("p", "mm", "a4");
  const text = element.innerText || element.textContent || "";
  const lines = pdf.splitTextToSize(text, 180);

  let y = 20;
  for (const line of lines) {
    if (y > 270) {
      pdf.addPage();
      y = 20;
    }
    pdf.text(line, 15, y);
    y += 7;
  }

  pdf.save(filename);
}

/**
 * Download PDF directly from a server endpoint.
 */
export async function downloadPDFFromServer(url: string, filename: string): Promise<void> {
  try {
    const response = await fetch(url);
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const blob = await response.blob();
    const downloadUrl = window.URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = downloadUrl;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    window.URL.revokeObjectURL(downloadUrl);
  } catch (err) {
    console.error("Server PDF download failed:", err);
    throw err;
  }
}
