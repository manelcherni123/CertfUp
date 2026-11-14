"""Construit ``tekup_catalog.json`` à partir des relevés du site officiel TEK-UP.

Ce script est l'outil de maintenance du fichier de données. Il ne fait AUCUN appel
réseau : il fige ce qui a été relevé manuellement sur le site officiel, avec la
date de consultation et l'URL de chaque source. L'import en base est réalisé par
la commande ``python manage.py import_tekup_catalog`` (idempotente).

Règles appliquées :
- toutes les certifications proviennent du menu « Certifications » du site
  tek-up.de (page de référence https://tek-up.de/certif/) ou des pages
  fournisseurs du même site ;
- aucune donnée n'est inventée : un champ inconnu vaut ``null`` et s'affiche
  « Non renseigné » ;
- les fiches détaillées ne reprennent que des informations publiées par
  l'éditeur (URL et date de consultation conservées) ;
- les libellés d'origine TEK-UP sont conservés dans ``libelle_tekup``.

Usage : python catalog/data/build_tekup_catalog.py
"""

import json
from pathlib import Path

DATE = "2026-11-14"
TEKUP_CERTIF = "https://tek-up.de/certif/"
TEKUP_MENU_PAGE = "https://tek-up.de/fr-ltc/"

PROVIDERS = {
    "Linux Professional Institute": {
        "page_tekup": "https://tek-up.de/linux-professional-institute-2/",
        "description_tekup": (
            "Le Linux Professional Institute (LPI) propose un programme de "
            "certification professionnelle Linux à trois niveaux : LPIC-1, LPIC-2 "
            "et LPIC-3."
        ),
    },
    "Linux Foundation": {"page_tekup": "https://tek-up.de/linux-foundation/"},
    "Red Hat": {"page_tekup": "https://tek-up.de/redhat/"},
    "Tekonsult": {"page_tekup": "https://tek-up.de/tekonsult/"},
    "EC-Council": {
        "page_tekup": "https://tek-up.de/ec-council-tunisia/",
        "description_tekup": (
            "TEK-UP se présente comme premier revendeur tunisien agréé EC-Council. "
            "Chaque package iLearn comprend un an d'accès aux cours vidéo, un examen "
            "de certification et l'accès aux laboratoires iLabs."
        ),
    },
    "IIB Council": {"page_tekup": "https://tek-up.de/iib-council/"},
    "Offensive Security": {"page_tekup": "https://tek-up.de/offensive-security/"},
    "Oracle": {"page_tekup": "https://tek-up.de/oracle/"},
    "Cisco": {
        "page_tekup": "https://tek-up.de/cisco/",
        "description_tekup": (
            "Le programme Cisco Career Certification est organisé en niveaux : "
            "Entry, Associate, Professional, Expert et Architect."
        ),
    },
    "Huawei": {
        "page_tekup": "https://tek-up.de/huawei/",
        "description_tekup": (
            "TEK-UP participe au programme HAINA, partenariat Huawei qui permet "
            "d'intégrer les formations et certifications Huawei au cursus."
        ),
    },
    "Google Developers": {"page_tekup": "https://tek-up.de/google-developers/"},
    "Juniper": {"page_tekup": "https://tek-up.de/juniper/"},
    "Microsoft": {"page_tekup": "https://tek-up.de/microsoft-its/"},
    "Microsoft ITS": {"page_tekup": "https://tek-up.de/microsoft-its/"},
    "Amazon Web Services": {"page_tekup": "https://tek-up.de/amazon-certif/"},
    "Python Institute": {"page_tekup": "https://tek-up.de/python-institute/"},
    "Palo Alto Networks": {"page_tekup": "https://tek-up.de/palo-alto/"},
    "Fortinet": {"page_tekup": "https://tek-up.de/fortinet-2/"},
}

# TEK-UP field > sub-field  ->  (domaine Certi-Up, sous-domaine en français)
F = {
    "cloud_aiml": ("ia_data", "IA, Machine Learning et Data Science (cloud)",
                   "Cloud technologies > AI/ML & Data science"),
    "cloud_appdev": ("cloud", "Développement et gestion d'applications cloud",
                     "Cloud technologies > Applications development and management"),
    "cloud_containers": ("cloud", "Cloud et conteneurs",
                         "Cloud technologies > Cloud & containers"),
    "cloud_admin": ("cloud", "Administration cloud",
                    "Cloud technologies > Cloud administration"),
    "cloud_data": ("ia_data", "Ingénierie et analyse de données",
                   "Cloud technologies > Data engineering and analytics"),
    "cloud_db": ("bases_de_donnees", "Administration de bases de données (cloud)",
                 "Cloud technologies > DB administration"),
    "cloud_devops": ("devops", "DevOps et automatisation (cloud)",
                     "Cloud technologies > Devops & automation"),
    "cloud_sec": ("securite", "Sécurité des systèmes d'information (cloud)",
                  "Cloud technologies > Information systems security"),
    "cloud_sysops": ("administration_systeme", "Administration système et opérations IT",
                     "Cloud technologies > System administration and IT operations"),
    "de_ai": ("ia_data", "Intelligence artificielle",
              "Data engineering > Artificial intelligence"),
    "de_bigdata": ("ia_data", "Big Data", "Data engineering > Big data"),
    "devops": ("devops", "DevOps et automatisation",
               "Devops & automation > Devops & automation"),
    "isa_db": ("bases_de_donnees", "Administration de bases de données",
               "Information systems administration > DB administration"),
    "isa_net": ("reseaux", "Administration réseau",
                "Information systems administration > Network administration"),
    "isa_sys": ("administration_systeme", "Administration système",
                "Information systems administration > System administration"),
    "gov_secmgmt": ("gouvernance", "Management de la sécurité de l'information",
                    "Information systems management, audit and governance > Information security management"),
    "gov_itgov": ("gouvernance", "Management et gouvernance IT",
                  "Information systems management, audit and governance > IT management and governance"),
    "gov_itsm": ("gouvernance", "Gestion des services IT",
                 "Information systems management, audit and governance > IT service management"),
    "sec_blue": ("securite", "Sécurité défensive (Blue Team)",
                 "Information systems security > Defensive security/blue team"),
    "sec_net": ("securite", "Sécurité réseau",
                "Information systems security > Network security"),
    "sec_red": ("securite", "Sécurité offensive (Red Team)",
                "Information systems security > Offensive security/red team"),
    "pm": ("gestion_projet", "Gestion de projet agile",
           "Project management > Project management"),
    "sw_android": ("developpement", "Développement Android", "Software programming > Android"),
    "sw_java": ("developpement", "Développement Java", "Software programming > Java"),
    "sw_python": ("developpement", "Développement Python", "Software programming > Python"),
    "storage": ("stockage", "Technologies de stockage",
                "Storage technologies > Storage technologies"),
    "telecom": ("telecom", "Télécommunications", "Telecom"),
}

HUAWEI = "https://e.huawei.com/en/talent/#/cert/product-details?"


def c(ref, nom, label, fournisseur, field, url, code_examen=None, **extra):
    domaine, sous_domaine, categorie = F[field]
    item = {
        "ref": ref,
        "nom": nom,
        "libelle_tekup": label,
        "fournisseur": fournisseur,
        "domaine": domaine,
        "sous_domaine": sous_domaine,
        "categorie_tekup": categorie,
        "source_url": url,
        "provider_url": PROVIDERS.get(fournisseur, {}).get("page_tekup"),
        "code_examen": code_examen,
        "source_catalogue": TEKUP_CERTIF,
    }
    item.update(extra)
    return item


MS = "https://learn.microsoft.com/en-us/certifications/exams/"
AWS = "https://aws.amazon.com/fr/certification/"

CERTS = [
    # ---------------- Cloud technologies ----------------
    c("AWS-MLS", "AWS Certified Machine Learning – Specialty", "Aws Machine Learning specialty",
      "Amazon Web Services", "cloud_aiml", AWS + "certified-machine-learning-specialty/"),
    c("AI-900", "Microsoft Azure AI Fundamentals", "Azure AI 900", "Microsoft", "cloud_aiml",
      MS + "ai-900", "AI-900", legacy_codes=["AI-900"], detail="AI-900"),
    c("DP-100", "Examen Microsoft DP-100", "DP-100", "Microsoft", "cloud_aiml", MS + "dp-100", "DP-100"),
    c("AWS-DVA", "AWS Certified Developer – Associate", "AWS Developer Associate",
      "Amazon Web Services", "cloud_appdev", AWS + "certified-developer-associate/"),
    c("CKAD", "Certified Kubernetes Application Developer (CKAD)", "CKAD", "Linux Foundation",
      "cloud_containers",
      "https://training.linuxfoundation.org/certification/certified-kubernetes-application-developer-ckad/"),
    c("CKA", "Certified Kubernetes Administrator (CKA)", "CKA", "Linux Foundation",
      "cloud_containers", "https://www.cncf.io/certification/cka/"),
    c("DCA", "Docker Certified Associate (DCA)", "Docker certified associate", "Mirantis",
      "cloud_containers", "https://training.mirantis.com/certification/dca-certification-exam/"),
    c("AWS-SAA", "AWS Certified Solutions Architect – Associate", "AWS Solution Architect Associate",
      "Amazon Web Services", "cloud_admin", AWS + "certified-solutions-architect-associate/",
      legacy_codes=["AWS-SAA"]),
    c("AWS-CCP", "AWS Certified Cloud Practitioner", "Aws certified cloud practitioner",
      "Amazon Web Services", "cloud_admin", AWS + "certified-cloud-practitioner/", "CLF-C02",
      legacy_codes=["AWS-CP"], detail="AWS-CCP"),
    c("AWS-SAP", "AWS Certified Solutions Architect – Professional",
      "AWS Certified Solutions Architect - Professional", "Amazon Web Services", "cloud_admin",
      AWS + "certified-solutions-architect-professional/"),
    c("HCIA-CLOUD", "HCIA-Cloud Computing", "HACIA Cloud Computing", "Huawei", "cloud_admin",
      HUAWEI + "certifiedProductId=645&authenticationLevel=CTYPE_CARE_HCIA&technicalField=PSC&version=5.0"),
    c("JNCIA-CLOUD", "JNCIA-Cloud", "JNCIA-Cloud", "Juniper", "cloud_admin",
      "https://www.juniper.net/us/en/training/certification/tracks/cloud/jncia-cloud.html"),
    c("AZ-900", "Microsoft Azure Fundamentals", "Azure 900", "Microsoft", "cloud_admin",
      MS + "az-900", "AZ-900", legacy_codes=["AZ-900"], detail="AZ-900"),
    c("AZ-104", "Examen Microsoft AZ-104", "Azure 104", "Microsoft", "cloud_admin", MS + "az-104",
      "AZ-104", legacy_codes=["AZ-104"]),
    c("DP-203", "Examen Microsoft DP-203", "DP-203", "Microsoft", "cloud_data", MS + "dp-203", "DP-203"),
    c("AWS-DAS", "AWS Certified Data Analytics – Specialty", "AWS Certified Data Analytics - Specialty",
      "Amazon Web Services", "cloud_data", AWS + "certified-data-analytics-specialty/"),
    c("DA-100", "Examen Microsoft DA-100", "DA-100", "Microsoft", "cloud_data", MS + "da-100", "DA-100"),
    c("PL-300", "Examen Microsoft PL-300", "PL-300", "Microsoft", "cloud_data", MS + "pl-300", "PL-300"),
    c("DP-900", "Microsoft Azure Data Fundamentals", "DP-900", "Microsoft", "cloud_db", MS + "dp-900",
      "DP-900", legacy_codes=["DP-900"], detail="DP-900"),
    c("AWS-DOP", "AWS Certified DevOps Engineer – Professional", "AWS Certified DevOps Engineer",
      "Amazon Web Services", "cloud_devops", AWS + "certified-devops-engineer-professional/"),
    c("AWS-SCS", "AWS Certified Security – Specialty", "AWS Certified Security – Specialty",
      "Amazon Web Services", "cloud_sec", AWS + "certified-security-specialty/"),
    c("AZ-500", "Examen Microsoft AZ-500", "Azure 500", "Microsoft", "cloud_sec", MS + "az-500", "AZ-500"),
    c("SC-900", "Examen Microsoft SC-900", "SC-900", "Microsoft", "cloud_sec", MS + "sc-900", "SC-900"),
    c("SC-200", "Examen Microsoft SC-200", "SC-200", "Microsoft", "cloud_sec", MS + "sc-200", "SC-200"),
    c("AWS-SOA", "AWS Certified SysOps Administrator – Associate", "AWS Certified SysOps Administrator",
      "Amazon Web Services", "cloud_sysops", AWS + "certified-sysops-admin-associate/"),
    # ---------------- Data engineering ----------------
    c("HCIA-AI", "HCIA-AI", "HCIA AI", "Huawei", "de_ai",
      HUAWEI + "certifiedProductId=345&authenticationLevel=CTYPE_CARE_HCIA&technicalField=PSC&version=3.0"),
    c("HCIP-AI", "HCIP-AI", "HCIP AI", "Huawei", "de_ai",
      HUAWEI + "certifiedProductId=275&authenticationLevel=CTYPE_CARE_HCIP&technicalField=PSC&version=2.0"),
    c("HCIA-BIGDATA", "HCIA-Big Data", "HCIA BIG DATA", "Huawei", "de_bigdata",
      HUAWEI + "certifiedProductId=411&authenticationLevel=CTYPE_CARE_HCIA&technicalField=PSC&version=3.0"),
    # ---------------- DevOps & automation ----------------
    c("CJE", "Certified Jenkins Engineer (CJE)", "Jenkins Engineer - CJE", "CloudBees", "devops",
      "https://www.cloudbees.com/jenkins/certification"),
    c("TERRAFORM-ASSOC", "HashiCorp Terraform Associate", "Terraform Associate", "HashiCorp", "devops",
      "https://www.hashicorp.com/certification/terraform-associate"),
    # ---------------- Information systems administration ----------------
    c("ORACLE-SQL-EXPERT", "Oracle Database SQL Expert", "Database SQL Expert", "Oracle", "isa_db",
      "https://education.oracle.com/oracle-database-sql-certified-associate/trackp_457",
      note="Le site TEK-UP renvoie vers la même page officielle que « Database Associate »."),
    c("1Z0-144", "Oracle Database 11g : Program with PL/SQL", "Database PL/SQL 11g 1z0-144", "Oracle",
      "isa_db", "https://education.oracle.com/oracle-database-11g-program-with-pl-sql/pexam_1Z0-144",
      "1Z0-144"),
    c("ORACLE-DB-ASSOC", "Oracle Database SQL Certified Associate", "Database Associate", "Oracle",
      "isa_db", "https://education.oracle.com/oracle-database-sql-certified-associate/trackp_457"),
    c("CCNA", "Cisco Certified Network Associate (CCNA)", "CCNA", "Cisco", "isa_net",
      "https://www.cisco.com/c/en/us/training-events/training-certifications/exams/current-list/ccna-200-301.html",
      "200-301", legacy_codes=["CCNA"], detail="CCNA"),
    c("CCNP-ENARSI", "CCNP ENARSI", "CCNP ENARSI", "Cisco", "isa_net",
      "https://www.cisco.com/c/en/us/training-events/training-certifications/exams/current-list/enarsi-300-410.html",
      "300-410"),
    c("CCNP-ENCOR", "CCNP ENCOR", "CCNP ENCOR", "Cisco", "isa_net",
      "https://www.cisco.com/c/en/us/training-events/training-certifications/exams/current-list/encor-350-401.html",
      "350-401"),
    c("HCIA-DATACOM", "HCIA-Datacom", "HCIA DATACOM", "Huawei", "isa_net",
      HUAWEI + "certifiedProductId=287&authenticationLevel=CTYPE_CARE_HCIA&technicalField=IIC&version=1.0"),
    c("HCIA-WLAN", "HCIA-WLAN", "HCIA WLAN", "Huawei", "isa_net",
      HUAWEI + "&certifiedProductId=377&authenticationLevel=CTYPE_CARE_HCIA&technicalField=IIC&version=3.0&"),
    c("HCIP-RS", "HCIP-R&S", "HCIP R&S", "Huawei", "isa_net",
      HUAWEI + "certifiedProductId=445&authenticationLevel=CTYPE_CARE_HCIE&technicalField=IIC&version=3.0"),
    c("HCIA-RS", "HCIA-R&S", "HCIA R&S", "Huawei", "isa_net",
      HUAWEI + "&certifiedProductId=287&authenticationLevel=CTYPE_CARE_HCIA&technicalField=IIC&version=1.0&",
      note="Le site TEK-UP renvoie vers la même page officielle que « HCIA DATACOM »."),
    c("JNCIA-JUNOS", "JNCIA-Junos", "JNCIA-Junos", "Juniper", "isa_net",
      "https://www.juniper.net/us/en/training/certification/tracks/junos/jncia-junos.html"),
    c("JNCDA", "Juniper Design (JNCDA)", "Juniper Design", "Juniper", "isa_net",
      "https://www.juniper.net/us/en/training/certification/tracks/design/jncda.html"),
    c("LPI101", "LPIC-1 — Examen LPI101", "LPI101", "Linux Professional Institute", "isa_sys",
      "https://www.lpi.org/fr/our-certifications/lpic-1-overview", legacy_codes=["LPI-1"]),
    c("LPI102", "LPIC-1 — Examen LPI102", "LPI102", "Linux Professional Institute", "isa_sys",
      "https://www.lpi.org/fr/our-certifications/lpic-1-overview"),
    c("LPI201", "LPIC-2 — Examen LPI201", "LPI201", "Linux Professional Institute", "isa_sys",
      "https://www.lpi.org/our-certifications/lpic-2-overview"),
    c("LPI202", "LPIC-2 — Examen LPI202", "LPI202", "Linux Professional Institute", "isa_sys",
      "https://www.lpi.org/our-certifications/lpic-2-overview"),
    c("LPI303", "LPIC-3 — Examen LPI303", "LPI303", "Linux Professional Institute", "isa_sys",
      "https://www.lpi.org/our-certifications/lpic-3-306-overview"),
    c("LPI304", "LPIC-3 — Examen LPI304", "LPI304", "Linux Professional Institute", "isa_sys",
      "https://www.lpi.org/our-certifications/lpic-3-306-overview"),
    c("LFCS", "Linux Foundation Certified System Administrator (LFCS)", "LFCS", "Linux Foundation",
      "isa_sys", "https://training.linuxfoundation.org/certification/linux-foundation-certified-sysadmin-lfcs/"),
    c("RHCE", "Red Hat Certified Engineer (RHCE)", "RHCE EX-294", "Red Hat", "isa_sys",
      "https://www.redhat.com/fr/services/training/ex294-red-hat-certified-engineer-rhce-exam-red-hat-enterprise-linux-8",
      "EX294"),
    c("RHCSA", "Red Hat Certified System Administrator (RHCSA)", "RHCSA EX-200", "Red Hat", "isa_sys",
      "https://www.redhat.com/fr/services/training/ex200-red-hat-certified-system-administrator-rhcsa-exam",
      "EX200"),
    c("EX180", "Red Hat EX-180", "EX-180", "Red Hat", "isa_sys",
      "https://www.redhat.com/fr/services/training/pe180-preliminary-exam-containers-kubernetes-openshift",
      "EX180"),
    c("EX280", "Red Hat EX-280", "EX-280", "Red Hat", "isa_sys",
      "https://www.redhat.com/fr/services/training/ex280-red-hat-certificate-expertise-platform-service-exam",
      "EX280"),
    c("70-740", "Examen Microsoft 70-740", "70-740", "Microsoft", "isa_sys",
      "https://learn.microsoft.com/fr-fr/certifications/exams/70-740", "70-740"),
    c("70-741", "Examen Microsoft 70-741", "70-741", "Microsoft", "isa_sys", MS + "70-741", "70-741"),
    c("70-742", "Examen Microsoft 70-742", "70-742", "Microsoft", "isa_sys", MS + "70-742", "70-742"),
    # ---------------- Management, audit & governance ----------------
    c("ISO27001-LI", "PECB ISO/IEC 27001 Lead Implementer", "Iso 27001 lead implementer", "PECB",
      "gov_secmgmt",
      "https://pecb.com/fr/education-and-certification-for-individuals/iso-iec-27001/iso-iec-27001-lead-implementer"),
    c("ISO27001-LA", "PECB ISO/IEC 27001 Lead Auditor", "Iso 27001 lead auditor", "PECB", "gov_secmgmt",
      "https://pecb.com/fr/education-and-certification-for-individuals/iso-iec-27001/iso-iec-27001-lead-auditor"),
    c("ISO27001-F", "PECB ISO/IEC 27001 Foundation", "ISO/IEC 27001 Foundation", "PECB", "gov_secmgmt",
      "https://pecb.com/fr/education-and-certification-for-individuals/iso-iec-27001/iso-iec-27001-foundation"),
    c("ISO27005-RM", "PECB ISO/IEC 27005 Risk Manager", "ISO/CEI 27005 Risk", "PECB", "gov_secmgmt",
      "https://pecb.com/fr/education-and-certification-for-individuals/iso-iec-27005/iso-iec-27005-risk-manager"),
    c("COBIT-F", "COBIT Foundation", "Cobit foundation", "ISACA", "gov_itgov",
      "https://www.isaca.org/credentialing/cobit/cobit-foundation"),
    c("ITIL4-F", "ITIL 4 Foundation", "ITIL foundation", "AXELOS", "gov_itsm",
      "https://www.axelos.com/certifications/itil-service-management/itil-4-foundation/"),
    # ---------------- Information systems security ----------------
    c("CND", "Certified Network Defender (CND)", "CND", "EC-Council", "sec_blue",
      "https://www.eccouncil.org/programs/certified-network-defender-cnd-fr/"),
    c("CHFI", "Computer Hacking Forensic Investigator (CHFI)", "CHFI", "EC-Council", "sec_blue",
      "https://www.eccouncil.org/programs/computer-hacking-forensic-investigator-chfi/"),
    c("NSE7", "Fortinet NSE 7", "NSE 7", "Fortinet", "sec_net",
      "https://training.fortinet.com/local/staticpage/view.php?page=nse_7"),
    c("NSE5", "Fortinet NSE 5", "NSE 5", "Fortinet", "sec_net",
      "https://training.fortinet.com/local/staticpage/view.php?page=nse_5"),
    c("NSE4", "Fortinet NSE 4", "NSE 4", "Fortinet", "sec_net",
      "https://training.fortinet.com/local/staticpage/view.php?page=nse_4"),
    c("HCIA-SECURITY", "HCIA-Security", "HCIA Security", "Huawei", "sec_net",
      HUAWEI + "certifiedProductId=603&authenticationLevel=CTYPE_CARE_HCIA&technicalField=IIC&version=4.0"),
    c("PCCSA", "Palo Alto Networks PCCSA", "PCCSA", "Palo Alto Networks", "sec_net",
      "https://live.paloaltonetworks.com/t5/blogs/get-certified-in-cybersecurity-pcnse-pcnsa-pccsa/ba-p/242781"),
    c("PCNSA", "Palo Alto Networks PCNSA", "PCNSA", "Palo Alto Networks", "sec_net",
      "https://live.paloaltonetworks.com/t5/blogs/get-certified-in-cybersecurity-pcnse-pcnsa-pccsa/ba-p/242781"),
    c("JNCIA-SEC", "JNCIA-SEC", "JNCIA-SEC", "Juniper", "sec_net",
      "https://www.juniper.net/us/en/training/certification/tracks/security/jncia-sec.html"),
    c("JNCIS-SEC", "JNCIS-SEC", "JNCIS-SEC", "Juniper", "sec_net",
      "https://www.juniper.net/us/en/training/certification/tracks/security/jncis-sec.html"),
    c("EJPT", "eJPT", "eJPT", "eLearnSecurity (INE)", "sec_red",
      "https://elearnsecurity.com/product/ejpt-certification/"),
    c("OSCP", "OSCP", "OSCP", "Offensive Security", "sec_red", "https://www.offensive-security.com/pwk-oscp/"),
    c("OSCE", "OSCE", "OSCE", "Offensive Security", "sec_red", "https://www.offensive-security.com/ctp-osce/"),
    c("OSWP", "OSWP", "OSWP", "Offensive Security", "sec_red",
      "https://www.offensive-security.com/offsec/oscp-osce-oswp-review/"),
    c("CEH", "Certified Ethical Hacker (C|EH)", "C-EH", "EC-Council", "sec_red",
      "https://www.eccouncil.org/programs/certified-ethical-hacker-ceh-fr/", legacy_codes=["CEH"]),
    c("CRTP", "CRTP", "CRTP", "Altered Security", "sec_red", "https://www.credential.net/group/140735",
      note="Le lien TEK-UP pointe vers une page de vérification Credential.net."),
    # ---------------- Project management ----------------
    c("PSM-I", "Professional Scrum Master I (PSM I)", "PSM 1", "Scrum.org", "pm",
      "https://www.scrum.org/assessments/professional-scrum-master-i-certification", detail="PSM-I"),
    c("PSM-II", "Professional Scrum Master II (PSM II)", "PSM 2", "Scrum.org", "pm",
      "https://www.scrum.org/assessments/professional-scrum-master-ii-certification"),
    c("PSPO-I", "Professional Scrum Product Owner I (PSPO I)", "PSPO 1", "Scrum.org", "pm",
      "https://www.scrum.org/assessments/professional-scrum-product-owner-i-certification"),
    c("SCRUMSTUDY", "SCRUMstudy", "SCRUMstudy", "SCRUMstudy", "pm", "https://www.scrumstudy.com/"),
    c("SDC", "Scrum Developer Certified (SDC)", "scrum developer certified", "SCRUMstudy", "pm",
      "https://www.scrumstudy.com/certification/scrum-developer-certification"),
    # ---------------- Software programming ----------------
    c("AAD", "Associate Android Developer", "Android Associate Developer", "Google Developers", "sw_android",
      "https://developers.google.com/certification/associate-android-developer"),
    c("GOOGLE-APPDEV", "Application Developer (Google Developers)", "Application developper",
      "Google Developers", "sw_android",
      "https://developers.google.com/certification/associate-android-developer",
      note="Le site TEK-UP renvoie vers la même page officielle que « Android Associate Developer »."),
    c("OCA-JAVA", "Oracle Certified Associate, Java SE 8 Programmer", "OCA Java", "Oracle", "sw_java",
      "https://education.oracle.com/oracle-certified-associate-java-se-8-programmer/trackp_333"),
    c("OCP-JAVA", "Oracle Certified Professional, Java (OCP)", "OCP Java", "Oracle", "sw_java",
      "https://education.oracle.com/fr/catalogue-de-produits-outrackpath-trackp_357/trackp_357"),
    c("PCAP", "PCAP™ – Certified Associate Python Programmer", "PCAP", "Python Institute", "sw_python",
      "https://pythoninstitute.org/pcap", "PCAP-31-04", legacy_codes=["PCAP"], detail="PCAP"),
    c("PCEP", "PCEP™ – Certified Entry-Level Python Programmer", "PCEP", "Python Institute", "sw_python",
      "https://pythoninstitute.org/pcep", "PCEP-30-03", legacy_codes=["PCEP"], detail="PCEP"),
    # ---------------- Storage ----------------
    c("HCIA-STORAGE", "HCIA-Storage", "HCIA Storage", "Huawei", "storage",
      HUAWEI + "&certifiedProductId=349&authenticationLevel=CTYPE_CARE_HCIA&technicalField=IIC&version=4.5&"),
]

for code in ["TCLS-1", "TCLS-2", "TCLS-3", "TCIS-1", "TCIS-2", "TCBAS-1", "TCOTS-1", "TCOTS-2"]:
    CERTS.append(
        c(code, f"Tekonsult {code}", code, "Tekonsult", "telecom", "https://tek-up.de/tekonsult/",
          ressources=[{
              "titre": "TEKonsult Certification Program (PDF)",
              "type_ressource": "document",
              "url": "https://tek-up.de/wp-content/uploads/2019/06/TEKonsult-Certification-Program-1.pdf",
              "source": "Site officiel TEK-UP",
          }])
    )

# ---- Certifications listed on TEK-UP provider pages (not in the field menu) ----
EXTRA = [
    {
        "ref": "CBP", "nom": "Certified Blockchain Professional (C|BP)", "libelle_tekup": "C|BP",
        "fournisseur": "IIB Council", "domaine": "developpement",
        "sous_domaine": "Blockchain", "categorie_tekup": "Page fournisseur IIB Council",
        "source_url": "https://tek-up.de/iib-council/",
        "description": (
            "Certification de l'IIB Council destinée aux professionnels de la blockchain. "
            "Selon la page TEK-UP, elle démontre la capacité à construire et déployer des "
            "réseaux et technologies blockchain ; elle s'obtient en réussissant les examens C|BP."
        ),
        "provenance_description": "https://tek-up.de/iib-council/",
    },
    {
        "ref": "HCNA", "nom": "Huawei Certified Network Associate (HCNA)", "libelle_tekup": "HCNA",
        "fournisseur": "Huawei", "domaine": "reseaux", "sous_domaine": "Réseaux d'accès et DataCom",
        "categorie_tekup": "Page fournisseur Huawei", "source_url": "https://tek-up.de/huawei/",
        "description": (
            "Selon la page TEK-UP, l'examen couvre les bases théoriques xDSL, ATM, GPON, "
            "EPON et DataCom, ainsi que l'installation matérielle, l'usage de la ligne de "
            "commande et la supervision réseau avec SNMP."
        ),
        "provenance_description": "https://tek-up.de/huawei/",
    },
    {
        "ref": "HCNP", "nom": "Huawei Certified Network Professional (HCNP)", "libelle_tekup": "HCNP",
        "fournisseur": "Huawei", "domaine": "reseaux", "sous_domaine": "Réseaux IP",
        "categorie_tekup": "Page fournisseur Huawei", "source_url": "https://tek-up.de/huawei/",
        "description": (
            "Certification de niveau intermédiaire, selon la page TEK-UP, destinée aux "
            "ingénieurs de mise en service de réseaux IP, aux concepteurs réseau et aux "
            "profils recherchant une expertise en routage et commutation."
        ),
        "provenance_description": "https://tek-up.de/huawei/",
    },
    {
        "ref": "HCIE-CARRIER", "nom": "HCIE-Carrier", "libelle_tekup": "HCIE-Carrier",
        "fournisseur": "Huawei", "domaine": "telecom", "sous_domaine": "Réseaux opérateurs",
        "categorie_tekup": "Page fournisseur Huawei", "source_url": "https://tek-up.de/huawei/",
        "description": (
            "Selon la page TEK-UP, l'examen couvre les technologies Ethernet, VLAN, QinQ, "
            "STP/RSTP/MSTP, les protocoles de routage OSPF, IS-IS et BGP, ainsi que MPLS."
        ),
        "provenance_description": "https://tek-up.de/huawei/",
    },
]

ITS = [
    ("ITS-101", "ITS 101 — Networking", "reseaux", "ITS 101 Networking"),
    ("ITS-102", "ITS 102 — Network Security", "securite", "ITS 102 Network Security"),
    ("ITS-301", "ITS 301 — HTML and CSS", "developpement", "ITS 301 HTML and CSS"),
    ("ITS-302", "ITS 302 — JavaScript", "developpement", "ITS 302 Javascript"),
    ("ITS-303", "ITS 303 — Python", "developpement", "ITS 303 Python"),
    ("ITS-304", "ITS 304 — Java", "developpement", "ITS 304 Java"),
    ("ITS-306", "ITS 306 — HTML App Development", "developpement", "ITS 306 HTML App Development"),
    ("ITS-307", "ITS 307 — Artificial Intelligence", "ia_data", "ITS 307 Artificial Intel 0521"),
    ("ITS-COMPUTATIONAL", "ITS — Computational Thinking", "developpement", "ITS Computational Think 0821"),
    ("ITS-CLOUD", "ITS — Cloud Computing", "cloud", "ITS Cloud Computing"),
    ("ITS-DATABASES", "ITS — Databases", "bases_de_donnees", "ITS Databases"),
    ("ITS-DEVICE", "ITS — Device Configuration and Management", "administration_systeme",
     "ITS Device Configuration _ Management"),
    ("ITS-SOFTWARE", "ITS — Software Development", "developpement", "ITS Software Development"),
]
for ref, nom, domaine, label in ITS:
    EXTRA.append({
        "ref": ref, "nom": nom, "libelle_tekup": label, "fournisseur": "Microsoft ITS",
        "domaine": domaine, "sous_domaine": "Information Technology Specialist (ITS)",
        "categorie_tekup": "Page fournisseur Microsoft ITS",
        "source_url": "https://tek-up.de/microsoft-its/",
        "note": "Listée sur la page TEK-UP « Microsoft ITS » (guides d'étude ITS).",
    })

for item in EXTRA:
    item.setdefault("provider_url", PROVIDERS.get(item["fournisseur"], {}).get("page_tekup"))
    item.setdefault("code_examen", None)
    item["source_catalogue"] = item["source_url"]
    CERTS.append(item)


# ---------------------------------------------------------------------------
# Detailed sheets — only information published by the vendor.
# Module = official exam domain (with official weight); chapter = official
# sub-objective; "contenu" = official bullet points (translated to French).
# Durations are NOT published by vendors: they stay null.
# ---------------------------------------------------------------------------

def mod(titre, poids, chapitres, description=None):
    return {"titre": titre, "poids_examen": poids, "description": description, "chapitres": chapitres}


def ch(titre, points):
    return {"titre": titre, "points": points}


DETAILS = {
    "AZ-900": {
        "sources": ["https://learn.microsoft.com/en-us/certifications/resources/study-guides/az-900"],
        "note_source": "Compétences mesurées au 20 juillet 2026 (guide d'étude officiel Microsoft).",
        "niveau": "debutant", "niveau_officiel": "Fundamentals",
        "description": (
            "Certification fondamentale qui démontre une connaissance de base des concepts "
            "du cloud en général et de Microsoft Azure en particulier. Microsoft la présente "
            "comme un point de départ courant pour une carrière sur Azure."
        ),
        "public_cible": (
            "Professionnels de l'informatique souhaitant démontrer des connaissances "
            "fondamentales du cloud et d'Azure, avec une expérience dans un domaine IT "
            "(gestion d'infrastructure, gestion de bases de données ou développement logiciel)."
        ),
        "objectifs": [
            "Décrire les concepts du cloud",
            "Décrire l'architecture et les services Azure",
            "Décrire la gestion et la gouvernance Azure",
        ],
        "competences": [
            "Décrire les composants architecturaux d'Azure",
            "Décrire les services de calcul, réseau et stockage Azure",
            "Décrire les fonctionnalités pour sécuriser, gouverner et administrer Azure",
        ],
        "note_reussite": "700 / 1000",
        "modalites": "Une prolongation de 30 minutes peut être demandée si l'examen n'est pas disponible dans la langue souhaitée.",
        "modules": [
            mod("Décrire les concepts du cloud", "25–30 %", [
                ch("Décrire le cloud computing", ["Définir le cloud computing", "Décrire le modèle de responsabilité partagée", "Définir les modèles de cloud : public, privé et hybride", "Identifier les cas d'usage de chaque modèle", "Décrire le modèle basé sur la consommation", "Comparer les modèles de tarification cloud", "Décrire le serverless"]),
                ch("Décrire les avantages des services cloud", ["Haute disponibilité et scalabilité", "Fiabilité et prévisibilité", "Sécurité et gouvernance", "Facilité de gestion"]),
                ch("Décrire les types de services cloud", ["Décrire l'IaaS", "Décrire le PaaS", "Décrire le SaaS", "Identifier les cas d'usage de chaque type de service"]),
            ]),
            mod("Décrire l'architecture et les services Azure", "35–40 %", [
                ch("Composants architecturaux principaux d'Azure", ["Régions, paires de régions et régions souveraines", "Zones de disponibilité", "Centres de données Azure", "Ressources et groupes de ressources", "Abonnements", "Groupes d'administration", "Hiérarchie groupes de ressources / abonnements / groupes d'administration"]),
                ch("Services de calcul et de réseau Azure", ["Comparer conteneurs, machines virtuelles et fonctions", "Options de machines virtuelles (VM, VM Scale Sets, groupes à haute disponibilité, Azure Virtual Desktop)", "Ressources requises pour les machines virtuelles", "Options d'hébergement d'applications", "Réseau virtuel : sous-réseaux, peering, Azure DNS, VPN Gateway, ExpressRoute", "Points de terminaison publics et privés"]),
                ch("Services de stockage Azure", ["Comparer les services Azure Storage", "Niveaux de stockage", "Options de redondance", "Options et types de comptes de stockage", "Déplacement de fichiers : AzCopy, Storage Explorer, Azure File Sync", "Migration : Azure Migrate et Azure Data Box"]),
                ch("Identité, accès et sécurité Azure", ["Services d'annuaire : Microsoft Entra ID et Entra Domain Services", "Méthodes d'authentification : SSO, MFA, sans mot de passe", "Identités externes", "Accès conditionnel Microsoft Entra", "Contrôle d'accès en fonction du rôle (RBAC)", "Concept Zero Trust", "Modèle de défense en profondeur", "Microsoft Defender for Cloud"]),
            ]),
            mod("Décrire la gestion et la gouvernance Azure", "30–35 %", [
                ch("Gestion des coûts dans Azure", ["Facteurs influençant les coûts", "Calculatrice de prix", "Fonctionnalités de gestion des coûts", "Rôle des étiquettes (tags)"]),
                ch("Outils de gouvernance et de conformité", ["Microsoft Purview", "Azure Policy", "Verrous de ressources"]),
                ch("Outils de gestion et de déploiement des ressources", ["Portail Azure", "Azure Cloud Shell, Azure CLI et Azure PowerShell", "Azure Arc", "Infrastructure as Code (IaC)", "Azure Resource Manager et modèles ARM"]),
                ch("Outils de supervision", ["Azure Advisor", "Azure Service Health", "Azure Monitor : Log Analytics, alertes, Application Insights"]),
            ]),
        ],
    },
    "AI-900": {
        "sources": ["https://learn.microsoft.com/en-us/certifications/resources/study-guides/ai-900"],
        "note_source": "Compétences mesurées au 2 mai 2025. Microsoft indique que cet examen a été retiré le 30 juin 2026.",
        "statut_editeur": "retiree",
        "niveau": "debutant", "niveau_officiel": "Fundamentals",
        "description": (
            "Certification fondamentale qui démontre la connaissance des concepts de machine "
            "learning et d'intelligence artificielle ainsi que des services Microsoft Azure "
            "associés. Selon Microsoft, l'examen a été retiré le 30 juin 2026."
        ),
        "public_cible": (
            "Profils techniques comme non techniques ; l'expérience en data science ou en "
            "génie logiciel n'est pas requise. Une connaissance des concepts cloud de base "
            "et des applications client-serveur est utile."
        ),
        "objectifs": [
            "Décrire les charges de travail d'IA et leurs considérations",
            "Décrire les principes fondamentaux du machine learning sur Azure",
            "Décrire la vision par ordinateur, le NLP et l'IA générative sur Azure",
        ],
        "competences": [
            "Identifier les scénarios de régression, classification et clustering",
            "Appliquer les principes d'IA responsable",
            "Identifier les services Azure AI (Vision, Language, Speech, Azure OpenAI)",
        ],
        "debouches": [
            "Préparation aux certifications Azure Data Scientist Associate ou Azure AI Engineer Associate (non obligatoire selon Microsoft)",
        ],
        "note_reussite": "700 / 1000",
        "modules": [
            mod("Charges de travail d'IA et considérations", "15–20 %", [
                ch("Fonctionnalités des charges de travail d'IA courantes", ["Vision par ordinateur", "Traitement du langage naturel", "Traitement de documents", "IA générative"]),
                ch("Principes d'IA responsable", ["Équité", "Fiabilité et sécurité", "Confidentialité et sécurité", "Inclusion", "Transparence", "Responsabilité"]),
            ]),
            mod("Principes fondamentaux du machine learning sur Azure", "15–20 %", [
                ch("Techniques courantes de machine learning", ["Régression", "Classification", "Clustering", "Deep learning", "Architecture Transformer"]),
                ch("Concepts fondamentaux du machine learning", ["Caractéristiques (features) et étiquettes", "Jeux d'entraînement et de validation"]),
                ch("Capacités d'Azure Machine Learning", ["Machine learning automatisé", "Services de données et de calcul", "Gestion et déploiement de modèles"]),
            ]),
            mod("Vision par ordinateur sur Azure", "15–20 %", [
                ch("Types de solutions de vision", ["Classification d'images", "Détection d'objets", "Reconnaissance optique de caractères", "Détection et analyse faciales"]),
                ch("Outils et services Azure pour la vision", ["Azure AI Vision", "Azure AI Face"]),
            ]),
            mod("Traitement du langage naturel (NLP) sur Azure", "15–20 %", [
                ch("Scénarios NLP courants", ["Extraction de phrases clés", "Reconnaissance d'entités", "Analyse de sentiment", "Modélisation du langage", "Reconnaissance et synthèse vocales", "Traduction"]),
                ch("Outils et services Azure pour le NLP", ["Azure AI Language", "Azure AI Speech"]),
            ]),
            mod("IA générative sur Azure", "20–25 %", [
                ch("Fonctionnalités des solutions d'IA générative", ["Modèles d'IA générative", "Scénarios courants", "IA responsable pour l'IA générative"]),
                ch("Services d'IA générative Microsoft Azure", ["Azure AI Foundry", "Azure OpenAI Service", "Catalogue de modèles Azure AI Foundry"]),
            ]),
        ],
    },
    "DP-900": {
        "sources": ["https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/dp-900"],
        "note_source": "Compétences mesurées au 21 juillet 2026 (guide d'étude officiel Microsoft).",
        "niveau": "debutant", "niveau_officiel": "Fundamentals",
        "description": (
            "Certification fondamentale qui démontre la connaissance des concepts de données "
            "fondamentaux et des services de données Microsoft Azure associés."
        ),
        "public_cible": "Candidats qui commencent à travailler avec les données dans le cloud.",
        "objectifs": [
            "Décrire les concepts fondamentaux des données",
            "Identifier les considérations relatives aux données relationnelles et non relationnelles sur Azure",
            "Décrire une charge de travail analytique",
        ],
        "prerequis": [
            "Connaître les concepts de données relationnelles et non relationnelles",
            "Connaître les types de charges de travail (transactionnelles, analytiques)",
        ],
        "competences": [
            "Distinguer données structurées, semi-structurées et non structurées",
            "Identifier les services Azure SQL et Azure Cosmos DB",
            "Décrire l'analytique à grande échelle et Power BI",
        ],
        "debouches": [
            "Préparation aux certifications Azure Database Administrator Associate ou Azure Data Engineer Associate (non obligatoire selon Microsoft)",
        ],
        "note_reussite": "700 / 1000",
        "modules": [
            mod("Concepts fondamentaux des données", "25–30 %", [
                ch("Représenter les données", ["Données structurées", "Données semi-structurées", "Données non structurées"]),
                ch("Options de stockage des données", ["Formats courants de fichiers", "Magasins de données courants, dont les bases de données", "Magasins de données Azure selon les cas d'usage"]),
                ch("Charges de travail de données courantes", ["Charges transactionnelles", "Charges analytiques"]),
                ch("Rôles et responsabilités", ["Administrateur de bases de données", "Ingénieur de données", "Analyste de données"]),
            ]),
            mod("Données relationnelles sur Azure", "20–25 %", [
                ch("Concepts relationnels", ["Caractéristiques des données relationnelles", "Normalisation", "Instructions SQL courantes", "Objets de base de données courants"]),
                ch("Services de données relationnelles Azure", ["Famille Azure SQL : Azure SQL Database, SQL Managed Instance, SQL Server sur VM", "Services Azure pour les SGBD open source"]),
            ]),
            mod("Données non relationnelles sur Azure", "15–20 %", [
                ch("Capacités du stockage Azure", ["Azure Blob Storage", "Azure Files", "Azure Table Storage"]),
                ch("Azure Cosmos DB", ["Cas d'usage d'Azure Cosmos DB", "API d'Azure Cosmos DB"]),
            ]),
            mod("Charge de travail analytique", "25–30 %", [
                ch("Analytique à grande échelle", ["Ingestion et traitement des données", "Magasins de données analytiques", "Services d'analytique : Azure Databricks et Microsoft Fabric"]),
                ch("Analytique en temps réel", ["Données par lots et en flux", "Services Microsoft d'analytique en temps réel"]),
                ch("Visualisation avec Microsoft Power BI", ["Capacités de Power BI", "Modèles de données Power BI", "Choix des visualisations"]),
            ]),
        ],
    },
    "AWS-CCP": {
        "sources": [
            "https://aws.amazon.com/certification/certified-cloud-practitioner/",
            "https://docs.aws.amazon.com/aws-certification/latest/cloud-practitioner-02/cloud-practitioner-02.html",
        ],
        "note_source": "Guide d'examen officiel CLF-C02 et page de certification AWS.",
        "niveau": "debutant", "niveau_officiel": "Foundational",
        "description": (
            "Valide une compréhension fondamentale et globale du cloud AWS, de ses services "
            "et de sa terminologie. AWS la présente comme un point de départ pour les "
            "personnes sans expérience IT ou cloud préalable qui s'orientent vers le cloud."
        ),
        "public_cible": (
            "Candidats ayant jusqu'à 6 mois d'exposition à la conception, la mise en œuvre "
            "ou l'exploitation du cloud AWS (non obligatoire), en début de carrière cloud "
            "ou travaillant avec des équipes cloud."
        ),
        "objectifs": [
            "Comprendre les concepts du cloud",
            "Comprendre la sécurité et la conformité sur AWS",
            "Identifier les technologies et services AWS",
            "Comprendre la facturation, la tarification et le support",
        ],
        "prerequis": ["Aucun prérequis obligatoire (jusqu'à 6 mois d'exposition à AWS recommandés mais non requis)."],
        "duree_examen_minutes": 90, "nombre_questions": 65,
        "format_examen": "Questions à choix multiple (une bonne réponse) et à réponses multiples (deux bonnes réponses ou plus) ; 50 questions notées et 15 non notées.",
        "note_reussite": "700 / 1000 (score mis à l'échelle)",
        "langue_examen": "Arabe, anglais, français (France), allemand, italien, japonais, coréen, portugais (Brésil), espagnol (Amérique latine), espagnol (Espagne), chinois simplifié, chinois traditionnel",
        "modalites": "Centre de test Pearson VUE ou examen en ligne surveillé.",
        "valeur_indicative": "100.00", "devise": "USD",
        "modules": [
            mod("Concepts du cloud", "24 %", [
                ch("Avantages du cloud AWS", []), ch("Principes de conception du cloud AWS", []),
                ch("Avantages et stratégies de migration vers AWS", []), ch("Concepts d'économie du cloud", []),
            ]),
            mod("Sécurité et conformité", "30 %", [
                ch("Modèle de responsabilité partagée AWS", []),
                ch("Concepts de sécurité, gouvernance et conformité", []),
                ch("Capacités de gestion des accès AWS", []),
                ch("Composants et ressources de sécurité", []),
            ]),
            mod("Technologies et services cloud", "34 %", [
                ch("Méthodes de déploiement et d'exploitation", []), ch("Infrastructure mondiale AWS", []),
                ch("Services de calcul", []), ch("Services de bases de données", []),
                ch("Services réseau", []), ch("Services de stockage", []),
                ch("Services d'IA/ML et d'analytique", []), ch("Autres catégories de services AWS", []),
            ]),
            mod("Facturation, tarification et support", "12 %", [
                ch("Comparer les modèles de tarification AWS", []),
                ch("Ressources de facturation, budget et gestion des coûts", []),
                ch("Ressources techniques et offres AWS Support", []),
            ]),
        ],
    },
    "PCEP": {
        "sources": ["https://pythoninstitute.org/pcep"],
        "note_source": "Page officielle Python Institute (examen PCEP-30-03).",
        "niveau": "debutant", "niveau_officiel": "Entry",
        "description": (
            "Destinée aux débutants et aux étudiants, elle valide les connaissances de base "
            "en Python : syntaxe, types de données, structures de contrôle, collections, "
            "fonctions, exceptions, fichiers et quelques modules de la bibliothèque standard. "
            "Elle met l'accent sur la lecture et la compréhension du code."
        ),
        "public_cible": "Débutants et étudiants en programmation.",
        "prerequis": ["Aucun"],
        "objectifs": [
            "Comprendre les fondamentaux de la programmation Python",
            "Maîtriser les structures de contrôle et les collections",
            "Écrire des fonctions et gérer les exceptions",
        ],
        "competences": [
            "Lire et comprendre du code Python",
            "Utiliser listes, tuples, ensembles, dictionnaires et chaînes",
            "Manipuler des fichiers texte et CSV",
        ],
        "duree_examen_minutes": 50, "nombre_questions": 35,
        "format_examen": "Questions à choix unique, à choix multiple, interactives et basées sur des scénarios (TestNow™, OpenEDG).",
        "note_reussite": "70 %",
        "modalites": "Validité de la certification : 5 ans.",
        "modules": [
            mod("Fondamentaux de la programmation et de Python", "17 %", [
                ch("Structure du langage et exécution du code", ["Structure du langage, exécution, syntaxe et sémantique"]),
                ch("Mots-clés, littéraux et variables", ["Mots-clés, indentation, commentaires, littéraux et variables"]),
                ch("Opérateurs et conversions", ["Opérateurs, expressions, entrées/sorties et conversions de types"]),
            ]),
            mod("Flux de contrôle : conditions et boucles", "23 %", [
                ch("Instructions conditionnelles", ["Conditions simples, imbriquées et composées"]),
                ch("Boucles", ["Boucles while et for, range()"]),
                ch("Contrôle des boucles", ["Boucles imbriquées, break, continue et pass"]),
            ]),
            mod("Collections : listes, tuples, ensembles, dictionnaires et chaînes", "26 %", [
                ch("Manipuler les collections", ["Créer, accéder, modifier et parcourir des collections"]),
                ch("Indexation et structures imbriquées", ["Indexation, découpage, appartenance et structures imbriquées"]),
                ch("Chaînes de caractères", ["Méthodes de chaînes et formatage, dont les f-strings"]),
            ]),
            mod("Fonctions et exceptions", "20 %", [
                ch("Définir et appeler des fonctions", ["Définition, appel, valeurs de retour et paramètres"]),
                ch("Arguments", ["Arguments positionnels, nommés, par défaut et de longueur variable"]),
                ch("Portée et exceptions", ["Portée des variables et gestion try/except de base"]),
            ]),
            mod("Fichiers et imports de modules", "14 %", [
                ch("Fichiers texte", ["Lire, écrire et ajouter dans des fichiers texte"]),
                ch("Fichiers CSV", ["Manipuler des fichiers CSV avec le module csv"]),
                ch("Modules", ["Importer des modules et utiliser certaines fonctions de math et random"]),
            ]),
        ],
    },
    "PCAP": {
        "sources": ["https://pythoninstitute.org/pcap-exam-syllabus"],
        "note_source": "Programme officiel de l'examen PCAP-31-04 (Python Institute).",
        "niveau": "intermediaire", "niveau_officiel": "Associate",
        "description": (
            "Certification de niveau associé du Python Institute couvrant les modules et "
            "paquets, les exceptions, les chaînes, la programmation orientée objet, les "
            "constructions avancées et les entrées/sorties, ainsi que les tests, le débogage "
            "et le développement collaboratif."
        ),
        "objectifs": [
            "Structurer un projet en modules et paquets",
            "Programmer en orienté objet en Python",
            "Tester, déboguer et collaborer sur du code Python",
        ],
        "competences": [
            "Gérer les exceptions avancées et personnalisées",
            "Concevoir des classes, l'héritage et le polymorphisme",
            "Utiliser compréhensions, lambdas, closures et E/S fichiers",
        ],
        "duree_examen_minutes": 65, "nombre_questions": 42,
        "note_reussite": "72 %",
        "modules": [
            mod("Modules et paquets", "12 %", [
                ch("Importer et utiliser des modules et paquets", []),
                ch("Modules et paquets personnalisés", []),
                ch("Gestion des paquets externes", []),
            ]),
            mod("Exceptions", "12 %", [
                ch("Gestion avancée des exceptions", []), ch("Exceptions personnalisées", []),
            ]),
            mod("Chaînes de caractères", "9,5 %", [
                ch("Encodage des caractères et représentation du texte", []),
                ch("Analyse, validation et recherche dans les chaînes", []),
            ]),
            mod("Programmation orientée objet", "28,5 %", [
                ch("Fondements de l'orienté objet", []), ch("Propriétés des classes et des objets", []),
                ch("Méthodes", []), ch("Introspection des classes", []),
                ch("Héritage et polymorphisme", []), ch("Initialisation des objets", []),
            ]),
            mod("Constructions avancées et entrées/sorties", "24 %", [
                ch("Compréhensions", []), ch("Constructions de contrôle avancées", []),
                ch("Fonctions lambda et closures", []), ch("E/S fichiers et opérations sur le système de fichiers", []),
            ]),
            mod("Tests, débogage, développement collaboratif et assistance IA", "14 %", [
                ch("Tests et débogage", []), ch("Travail en équipe et collaboration", []),
                ch("Développement assisté par l'IA", []),
            ]),
        ],
    },
    "CCNA": {
        "sources": ["https://learningcontent.cisco.com/documents/marketing/exam-topics/200-301_CCNA_v2.0_Exam_Topics_PDF.pdf"],
        "note_source": "Sujets officiels de l'examen 200-301 CCNA v2.0 (Cisco).",
        "niveau": "intermediaire", "niveau_officiel": "Associate",
        "description": (
            "L'examen « Implementing and Administering Cisco Solutions (200-301 CCNA) v2.0 » "
            "valide les compétences en infrastructure et connectivité réseau, commutation et "
            "accès réseau, routage IP, services et sécurité réseau, ainsi qu'en IA et "
            "exploitation réseau. La réussite de l'examen donne la certification CCNA."
        ),
        "objectifs": [
            "Diagnostiquer l'infrastructure et la connectivité réseau",
            "Configurer la commutation, le routage IP et les services réseau",
            "Sécuriser et exploiter un réseau, y compris avec des outils d'IA",
        ],
        "competences": [
            "Adressage et sous-réseaux IPv4 / IPv6",
            "OSPFv2 / OSPFv3 en zone unique, HSRP / VRRP",
            "NAT/PAT, ACL IPv4, AAA, VPN IPsec",
            "Gestion de configuration (Ansible), SNMP, syslog",
        ],
        "duree_examen_minutes": 120,
        "modules": [
            mod("Infrastructure et connectivité réseau", "25 %", [
                ch("Interfaces et câblage cuivre / fibre", []),
                ch("Hyperviseurs, machines virtuelles et conteneurs", []),
                ch("Adressage IPv4 et sous-réseaux", []), ch("Adressage IPv6 et préfixes", []),
                ch("Principes du sans-fil", ["Bandes et canaux, RF, sécurité, interférences"]),
                ch("Connectivité des clients filaires et sans fil", ["Windows, macOS et Linux"]),
                ch("DHCPv4 client, serveur et relais", []),
            ]),
            mod("Commutation et accès réseau", "25 %", [
                ch("Connectivité commutateur-commutateur et commutateur-routeur", []),
                ch("Attributs de port de couche 2", []), ch("Documentation réseau avec CDP et LLDP", []),
                ch("Dépannage couches 2 et 3", []), ch("Rapid PVST+", []),
            ]),
            mod("Routage IP", "20 %", [
                ch("Lecture de la table de routage", []), ch("Routage statique IPv4 et IPv6", []),
                ch("OSPFv2 et OSPFv3 en zone unique", []), ch("HSRP et VRRP", []),
            ]),
            mod("Services et sécurité réseau", "20 %", [
                ch("Comptes locaux et clients AAA (TACACS+, RADIUS)", []), ch("Gestion des fichiers avec SFTP/SCP", []),
                ch("NAT / PAT sur IOS XE", []), ch("Diagnostic des enregistrements DNS", []),
                ch("VPN IPsec d'accès distant et site à site", []), ch("Listes de contrôle d'accès IPv4", []),
                ch("Fonctions de sécurité de couche 2", []),
            ]),
            mod("IA, exploitation et gestion du réseau", "10 %", [
                ch("Rôle de l'IA agentique dans l'exploitation réseau", []),
                ch("Choix de prompts pour l'IA générative", []), ch("Approches de gestion du réseau", []),
                ch("SNMP", []), ch("Outils de gestion de configuration (Ansible)", []),
                ch("Messages syslog", []),
            ]),
        ],
    },
    "PSM-I": {
        "sources": ["https://www.scrum.org/assessments/professional-scrum-master-i-certification"],
        "note_source": "Page officielle Scrum.org de l'évaluation PSM I.",
        "niveau": "debutant", "niveau_officiel": "Niveau fondamental de maîtrise de Scrum",
        "description": (
            "Valide la connaissance du cadre Scrum, des responsabilités du Scrum Master et "
            "de l'application de Scrum. Scrum.org la présente comme la preuve d'un niveau "
            "fondamental de maîtrise de Scrum."
        ),
        "objectifs": [
            "Comprendre et appliquer le cadre Scrum",
            "Développer les personnes et les équipes",
            "Gérer les produits avec agilité",
        ],
        "competences": ["Empirisme et valeurs Scrum", "Facilitation et coaching", "Gestion du Product Backlog"],
        "duree_examen_minutes": 60, "nombre_questions": 80,
        "format_examen": "Choix multiple, réponses multiples, vrai/faux.",
        "note_reussite": "85 %",
        "langue_examen": "Anglais, japonais, chinois simplifié (via scrum.org.cn)",
        "valeur_indicative": "200.00", "devise": "USD",
        "modules": [
            mod("Comprendre et appliquer le cadre Scrum", None, [
                ch("Empirisme", []), ch("Valeurs Scrum", []), ch("Équipe Scrum", []),
                ch("Événements", []), ch("Artefacts", []), ch("Définition de « Terminé »", []),
            ]),
            mod("Développer les personnes et les équipes", None, [
                ch("Équipes autogérées", []), ch("Facilitation", []), ch("Coaching", []),
            ]),
            mod("Gérer les produits avec agilité", None, [
                ch("Prévision et planification des releases", []), ch("Valeur du produit", []),
                ch("Gestion du Product Backlog", []), ch("Parties prenantes et clients", []),
            ]),
        ],
        "ressources": [
            {"titre": "Scrum Open — évaluation d'entraînement", "type_ressource": "exercice",
             "url": "https://www.scrum.org/assessments/professional-scrum-master-i-certification",
             "source": "Scrum.org"},
        ],
    },
}

for key, detail in DETAILS.items():
    for module in detail["modules"]:
        for chapter in module["chapitres"]:
            chapter.setdefault("points", [])


def main():
    refs = [item["ref"] for item in CERTS]
    assert len(refs) == len(set(refs)), "Références dupliquées"
    for item in CERTS:
        if item.get("detail"):
            assert item["detail"] in DETAILS, item["ref"]
    out = {
        "meta": {
            "source_catalogue": TEKUP_CERTIF,
            "page_consultee": TEKUP_MENU_PAGE,
            "date_consultation": DATE,
            "methode": (
                "Relevé du menu « Academia > Certifications » du site officiel tek-up.de "
                "(technical by provider / technical by field) et des pages fournisseurs. "
                "Les fiches détaillées proviennent des pages officielles des éditeurs."
            ),
            "frais_tekup": (
                "La page https://tek-up.de/tuition-fees/ indique des frais annuels de "
                "6 980 TND sans préciser si les examens de certification sont inclus : "
                "l'inclusion reste « Non renseigné »."
            ),
            "total_menu": sum(1 for i in CERTS if i["source_catalogue"] == TEKUP_CERTIF),
            "total": len(CERTS),
        },
        "fournisseurs": PROVIDERS,
        "certifications": CERTS,
        "details": DETAILS,
    }
    path = Path(__file__).with_name("tekup_catalog.json")
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{len(CERTS)} certifications ({out['meta']['total_menu']} du menu) -> {path}")


if __name__ == "__main__":
    main()
