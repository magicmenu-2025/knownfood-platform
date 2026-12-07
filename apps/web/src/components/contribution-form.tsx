"use client";

import { useState, type FormEvent } from "react";
import { contactHref } from "@/lib/site";
import { Download, CheckCircle2, AlertCircle } from "lucide-react";

type ContributionBrief = {
  format: "knowingfood.contribution-brief";
  version: 1;
  created_at: string;
  status: "prepared_not_submitted";
  contribution: {
    title: string;
    category: string;
    contributor_display_name: string | null;
    source_url: string | null;
    description: string;
    proposed_rights_basis: string;
    rights_details: string;
    attribution: string | null;
  };
  acknowledgments: {
    authorized_to_share: true;
    excludes_sensitive_or_confidential_information: true;
    download_is_not_submission_or_license_grant: true;
  };
};

const categories = [
  ["food", "Food and product information"],
  ["recipe", "Recipe"],
  ["kitchen", "Kitchen knowledge or research"],
  ["correction", "Correction or source update"],
  ["partnership", "Research or data partnership"],
] as const;

const rightsBases = [
  ["original", "Original work I am authorized to share"],
  ["public_domain", "Public-domain material with a documented source"],
  ["open_license", "Material with an identified open license"],
  ["permission", "Written permission from the rights holder"],
  ["source_reference", "A correction or reference to an existing source"],
] as const;

export function ContributionForm() {
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  function downloadBrief(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setMessage("");
    const form = event.currentTarget;
    if (!form.reportValidity()) return;
    const data = new FormData(form);
    const value = (name: string) => String(data.get(name) ?? "").trim();
    const title = value("title");
    const description = value("description");
    const rightsDetails = value("rights_details");
    const category = value("category");
    const rightsBasis = value("rights_basis");
    const sourceUrl = value("source_url");

    if (!title || !description || !rightsDetails) {
      setError("Add a title, a description and an explanation of your sharing rights.");
      return;
    }
    if (
      !categories.some(([key]) => key === category) ||
      !rightsBases.some(([key]) => key === rightsBasis)
    ) {
      setError("Choose a contribution type and the basis for sharing it.");
      return;
    }
    if (sourceUrl) {
      try {
        const source = new URL(sourceUrl);
        if (!["https:", "http:"].includes(source.protocol)) {
          setError("Use an https:// or http:// source link.");
          return;
        }
      } catch {
        setError("Enter a complete source link, including https:// or http://.");
        return;
      }
    }
    if (data.get("rights_confirmed") !== "on") {
      setError("Confirm that you are authorized to share the brief and that it excludes sensitive information.");
      return;
    }

    const brief: ContributionBrief = {
      format: "knowingfood.contribution-brief",
      version: 1,
      created_at: new Date().toISOString(),
      status: "prepared_not_submitted",
      contribution: {
        title,
        category,
        contributor_display_name: value("contributor") || null,
        source_url: sourceUrl || null,
        description,
        proposed_rights_basis: rightsBasis,
        rights_details: rightsDetails,
        attribution: value("attribution") || null,
      },
      acknowledgments: {
        authorized_to_share: true,
        excludes_sensitive_or_confidential_information: true,
        download_is_not_submission_or_license_grant: true,
      },
    };

    let downloadUrl: string | null = null;
    try {
      const blob = new Blob([JSON.stringify(brief, null, 2) + "\n"], {
        type: "application/json;charset=utf-8",
      });
      downloadUrl = URL.createObjectURL(blob);
      const link = document.createElement("a");
      const slug = title.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "").slice(0, 70);
      link.href = downloadUrl;
      link.download = `knownfood-${slug || "contribution"}.json`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      setMessage("Your download has started. Review the JSON brief on your device; nothing has been submitted or uploaded.");
    } catch {
      setError("The download could not be started. Your form is still here; please try again.");
    } finally {
      if (downloadUrl) {
        const completedUrl = downloadUrl;
        window.setTimeout(() => URL.revokeObjectURL(completedUrl), 1000);
      }
    }
  }

  return (
    <form className="contribution-form" onSubmit={downloadBrief}>
      <div className="editorial-grid">
        <div>
          <label htmlFor="contribution-title">Brief title <span aria-hidden="true">*</span></label>
          <input id="contribution-title" name="title" required maxLength={160} placeholder="What would you like to contribute?" />
        </div>
        <div>
          <label htmlFor="contribution-category">Contribution type <span aria-hidden="true">*</span></label>
          <select id="contribution-category" name="category" required defaultValue="">
            <option value="" disabled>Choose an area</option>
            {categories.map(([value, label]) => <option key={value} value={value}>{label}</option>)}
          </select>
        </div>
        <div>
          <label htmlFor="contribution-name">Contributor or organization <span className="subtle-note">(optional)</span></label>
          <input id="contribution-name" name="contributor" maxLength={160} autoComplete="organization" placeholder="How you would like to be identified" />
        </div>
        <div>
          <label htmlFor="contribution-source">Source or record link <span className="subtle-note">(optional)</span></label>
          <input id="contribution-source" name="source_url" type="url" maxLength={2048} placeholder="https://" />
        </div>
      </div>

      <div>
        <label htmlFor="contribution-description">Describe the contribution <span aria-hidden="true">*</span></label>
        <textarea id="contribution-description" name="description" rows={5} required maxLength={8000} aria-describedby="description-help" placeholder="Describe the information, its context and any known limitations." />
        <p id="description-help" className="subtle-note">For a correction, identify the record and the evidence supporting the change.</p>
      </div>

      <div>
        <label htmlFor="contribution-rights">Basis for sharing <span aria-hidden="true">*</span></label>
        <select id="contribution-rights" name="rights_basis" required defaultValue="">
          <option value="" disabled>Choose the applicable basis</option>
          {rightsBases.map(([value, label]) => <option key={value} value={value}>{label}</option>)}
        </select>
      </div>

      <div>
        <label htmlFor="contribution-rights-details">Sources, permission and restrictions <span aria-hidden="true">*</span></label>
        <textarea id="contribution-rights-details" name="rights_details" rows={4} required maxLength={5000} placeholder="Identify the rights holder, license or permission. Note any limits on adaptation, redistribution or commercial use." />
      </div>

      <div>
        <label htmlFor="contribution-attribution">Requested attribution <span className="subtle-note">(optional)</span></label>
        <input id="contribution-attribution" name="attribution" maxLength={500} placeholder="Credit, citation or acknowledgment to retain" />
      </div>

      <label className="contribution-confirmation" htmlFor="contribution-confirmed">
        <input id="contribution-confirmed" name="rights_confirmed" type="checkbox" required />
        <span>
          I am authorized to share the information in this brief. It excludes
          sensitive personal information, credentials and confidential records.
          I understand that downloading it does not submit a contribution or grant a license.
        </span>
      </label>

      <div className="page-actions">
        <button className="btn" type="submit">
          <Download size={17} aria-hidden="true" /> Download contribution brief
        </button>
        <span className="subtle-note">JSON file · prepared on your device</span>
      </div>

      {error && <p role="alert" className="subtle-note"><AlertCircle size={18} aria-hidden="true" /> {error}</p>}
      {message && <a className="btn" href={contactHref("Knowing.Food structured intake")}>Email the completed brief →</a>}
      {message && <p role="status" className="subtle-note"><CheckCircle2 size={18} aria-hidden="true" /> {message}</p>}
      <p className="subtle-note">Fields marked * are required. This form does not send data to a server or save it between visits.</p>
    </form>
  );
}
