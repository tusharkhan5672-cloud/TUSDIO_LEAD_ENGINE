
import streamlit as st
import pandas as pd
from pathlib import Path
from website_audit import audit_website

# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="TUSDIO Lead Intelligence Engine",
    page_icon="🎯",
    layout="wide"
)

# ==========================================
# DATABASE CONFIGURATION
# ==========================================

DATABASE_FILE = Path("leads.csv")

COLUMNS = [
    "name",
    "company",
    "niche",
    "linkedin_url",
    "instagram_url",
    "website",
    "email",
    "source",
    "audit",
    "score",
    "pain_point",
    "status"
]


def load_database():

    if not DATABASE_FILE.exists():
        empty_data = pd.DataFrame(columns=COLUMNS)
        empty_data.to_csv(DATABASE_FILE, index=False)
        return empty_data

    data = pd.read_csv(DATABASE_FILE)

    # Automatically add Instagram column to older databases
    if "instagram_url" not in data.columns:
        data["instagram_url"] = ""

    missing = set(COLUMNS) - set(data.columns)
    extra = set(data.columns) - set(COLUMNS)

    if missing or extra:
        raise ValueError(
            f"Database schema mismatch. Missing: {missing}. Extra: {extra}."
        )

    data = data[COLUMNS]

    data["score"] = pd.to_numeric(
        data["score"], errors="coerce"
    )

    # Save updated database structure
    data.to_csv(DATABASE_FILE, index=False)

    return data


def normalize(value):

    if pd.isna(value):
        return ""

    return str(value).strip().lower().rstrip("/")


def get_duplicate_key(row):

    email = normalize(row["email"])
    linkedin = normalize(row["linkedin_url"])
    instagram = normalize(row["instagram_url"])
    website = normalize(row["website"])
    company = normalize(row["company"])
    name = normalize(row["name"])

    if email:
        return ("email", email)

    if linkedin:
        return ("linkedin", linkedin)

    if instagram:
        return ("instagram", instagram)

    if website and company:
        return ("website_company", website, company)

    if company and name:
        return ("company_name", company, name)

    return ("row",) + tuple(normalize(row[col]) for col in COLUMNS)


# ==========================================
# LOAD DATABASE
# ==========================================

try:

    if "leads" not in st.session_state:
        st.session_state.leads = load_database()

except Exception as error:

    st.error(f"Database loading error: {error}")
    st.stop()

leads = st.session_state.leads


# ==========================================
# CUSTOM STYLING
# ==========================================

st.markdown("""
<style>

.stApp {
    background-color: #0b0b0b;
    color: #ffffff;
}

[data-testid="stSidebar"] {
    background-color: #141414;
}

div[data-testid="stMetric"] {
    background-color: #181818;
    padding: 20px;
    border: 1px solid #292929;
    border-radius: 12px;
}

h1, h2, h3 {
    color: #ffffff;
}

p {
    color: #aaaaaa;
}

</style>
""", unsafe_allow_html=True)


# ==========================================
# SIDEBAR
# ==========================================

st.sidebar.title("TUSDIO")
st.sidebar.caption("LEAD INTELLIGENCE ENGINE")
st.sidebar.divider()

page = st.sidebar.radio(
    "NAVIGATION",
    [
        "Dashboard",
        "Import Leads",
        "Website Audit",
        "Business Discovery",
        "Lead Database"
    ]
)

st.sidebar.divider()
st.sidebar.caption("Version 0.2 | Built for TUSDIO")


# ==========================================
# DASHBOARD
# ==========================================

if page == "Dashboard":

    st.title("Lead Intelligence Dashboard")
    st.caption("Discover. Analyze. Qualify. Convert.")

    st.divider()

    col1, col2, col3, col4 = st.columns(4)

    scores = pd.to_numeric(leads["score"], errors="coerce")

    col1.metric("TOTAL LEADS", len(leads))

    col2.metric(
        "QUALIFIED LEADS",
        int((scores >= 70).sum())
    )

    average_score = scores.mean()

    col3.metric(
        "AVERAGE SCORE",
        round(average_score, 1) if pd.notna(average_score) else 0
    )

    col4.metric(
        "CONTACTED",
        int(
            leads["status"].astype(str).str.strip().str.lower()
            .eq("contacted").sum()
        )
    )

    st.divider()

    st.subheader("Recent Leads")

    if leads.empty:

        st.info("No leads yet. Import your first CSV to get started.")

    else:

        st.dataframe(
            leads.tail(10),
            use_container_width=True,
            hide_index=True
        )


# ==========================================
# IMPORT LEADS
# ==========================================

elif page == "Import Leads":

    st.title("Import Leads")
    st.caption("Upload and validate your existing CSV lead database.")

    st.info(
        "Your CSV should contain 12 columns. "
        "Older 11-column CSV files are also supported. "
        "Extra or missing columns will be rejected."
    )

    uploaded_file = st.file_uploader(
        "Choose CSV file",
        type=["csv"]
    )

    if uploaded_file is not None:

        try:

            imported_data = pd.read_csv(
                uploaded_file,
                encoding="utf-8-sig"
            )

            imported_data.columns = [
                str(column).strip().lower()
                for column in imported_data.columns
            ]

            # Support older CSV files without Instagram URL
            if "instagram_url" not in imported_data.columns:
                imported_data["instagram_url"] = ""

            missing_columns = [
                col for col in COLUMNS
                if col not in imported_data.columns
            ]

            extra_columns = [
                col for col in imported_data.columns
                if col not in COLUMNS
            ]

            if missing_columns or extra_columns or len(imported_data.columns) != 12:

                st.error("CSV structure validation failed.")

                if missing_columns:
                    st.write("Missing columns:", missing_columns)

                if extra_columns:
                    st.write("Unexpected columns:", extra_columns)

            else:

                imported_data = imported_data[COLUMNS].copy()

                imported_data["score"] = pd.to_numeric(
                    imported_data["score"],
                    errors="coerce"
                )

                st.success("CSV structure validated successfully!")

                st.subheader("CSV Preview")

                st.dataframe(
                    imported_data.head(10),
                    use_container_width=True,
                    hide_index=True
                )

                st.write(f"Records found: **{len(imported_data)}**")

                if st.button(
                    "Import Leads",
                    type="primary",
                    use_container_width=True
                ):

                    existing = st.session_state.leads.copy()

                    seen_keys = {
                        get_duplicate_key(row)
                        for _, row in existing.iterrows()
                    }

                    new_rows = []
                    duplicate_count = 0

                    for _, row in imported_data.iterrows():

                        key = get_duplicate_key(row)

                        if key in seen_keys:
                            duplicate_count += 1
                            continue

                        new_rows.append(row)
                        seen_keys.add(key)

                    if new_rows:

                        new_data = pd.DataFrame(
                            new_rows,
                            columns=COLUMNS
                        )

                        updated_data = pd.concat(
                            [existing, new_data],
                            ignore_index=True
                        )

                        updated_data = updated_data[COLUMNS]

                        updated_data.to_csv(
                            DATABASE_FILE,
                            index=False
                        )

                        st.session_state.leads = updated_data

                    st.success(
                        f"Successfully imported {len(new_rows)} new leads!"
                    )

                    st.info(
                        f"Duplicate records skipped: {duplicate_count}"
                    )

                    st.rerun()

        except pd.errors.EmptyDataError:

            st.error("The uploaded CSV file is empty.")

        except pd.errors.ParserError:

            st.error("Unable to read this CSV. Please check its formatting.")

        except UnicodeDecodeError:

            st.error("Unsupported file encoding. Please save as UTF-8 CSV.")

        except Exception as error:

            st.error(f"Import error: {error}")


# ==========================================
# WEBSITE AUDIT
# ==========================================

elif page == "Website Audit":

    st.title("Website Audit")
    st.caption("Analyze website structure, basic SEO and mobile readiness.")

    website = st.text_input(
        "Enter website URL",
        placeholder="https://example.com"
    )

    if st.button(
        "Analyze Website",
        type="primary",
        use_container_width=True
    ):

        if not website.strip():

            st.warning("Please enter a website URL.")

        else:

            with st.spinner("Analyzing website..."):

                report = audit_website(website)

            if "error" in report:

                st.error(report["error"])

            else:

                st.success("Website analysis completed!")

                st.divider()

                st.subheader("Website Overview")

                col1, col2, col3 = st.columns(3)

                col1.metric(
                    "HTTP STATUS",
                    report["status_code"]
                )

                col2.metric(
                    "SEO ISSUES",
                    report["total_seo_issues"]
                )

                col3.metric(
                    "TOTAL IMAGES",
                    report["total_images"]
                )

                st.divider()

                st.subheader("Website Information")

                st.write("**Final URL:**", report["final_url"])
                st.write("**Website Title:**", report["title"] or "Not found")
                st.write("**Title Length:**", report["title_length"])

                st.write(
                    "**Meta Description:**",
                    report["meta_description"] or "Not found"
                )

                st.write(
                    "**Description Length:**",
                    report["description_length"]
                )

                st.divider()

                st.subheader("Mobile Readiness")

                if report["mobile_viewport"]:
                    st.success("Mobile viewport configuration found.")
                else:
                    st.warning("Mobile viewport configuration missing.")

                st.divider()

                st.subheader("Website Structure")

                col1, col2 = st.columns(2)

                col1.metric(
                    "Internal Links",
                    report["internal_links"]
                )

                col2.metric(
                    "External Links",
                    report["external_links"]
                )

                st.write("**H1 Headings**")

                if report["h1_headings"]:

                    for heading in report["h1_headings"]:
                        st.write(f"- {heading}")

                else:

                    st.write("No H1 headings found.")

                st.write("**H2 Headings**")

                if report["h2_headings"]:

                    for heading in report["h2_headings"]:
                        st.write(f"- {heading}")

                else:

                    st.write("No H2 headings found.")

                st.divider()

                st.subheader("Image Analysis")

                st.metric(
                    "Images Missing ALT Text",
                    report["images_missing_alt"]
                )

                st.divider()

                st.subheader("SEO Audit Results")

                if report["seo_issues"]:

                    for issue in report["seo_issues"]:
                        st.warning(issue)

                else:

                    st.success("No basic SEO issues detected!")


# ==========================================
# BUSINESS DISCOVERY
# ==========================================

elif page == "Business Discovery":

    from agents.business_discovery_agent import BusinessDiscoveryAgent
    from agents.osm_provider import OpenStreetMapProvider

    st.title("Business Discovery")
    st.caption("Discover and save businesses to your lead database.")

    col1, col2, col3 = st.columns(3)

    with col1:

        niche = st.text_input(
            "Business Category",
            placeholder="e.g. hospital, restaurant, cafe"
        )

    with col2:

        city = st.text_input("City", value="Gurgaon")

    with col3:

        limit = st.number_input(
            "Maximum Results",
            min_value=1,
            max_value=100,
            value=20
        )

    if st.button("Discover Businesses", type="primary"):

        if not niche.strip() or not city.strip():

            st.warning("Please enter a business category and city.")

        else:

            try:

                with st.spinner("Discovering businesses..."):

                    provider = OpenStreetMapProvider()
                    agent = BusinessDiscoveryAgent(provider=provider)

                    result = agent.run(
                        niche=niche,
                        city=city,
                        limit=int(limit)
                    )

                if result["success"]:

                    st.session_state.discovered_businesses = (
                        result["businesses"]
                    )

                    st.success(
                        f"Found {result['total_found']} businesses."
                    )

                else:

                    st.error(result["error"])

            except Exception as error:

                st.error(f"Discovery error: {error}")

    businesses = st.session_state.get(
        "discovered_businesses", []
    )

    if businesses:

        st.divider()
        st.subheader("Discovery Results")

        results_df = pd.DataFrame(businesses)

        st.dataframe(
            results_df,
            use_container_width=True,
            hide_index=True
        )

        if st.button(
            "Add All Results to Lead Database",
            type="primary",
            use_container_width=True
        ):

            existing = st.session_state.leads.copy()

            seen_keys = {
                get_duplicate_key(row)
                for _, row in existing.iterrows()
            }

            new_rows = []
            duplicate_count = 0

            for business in businesses:

                row = {
                    "name": business.get("name", ""),
                    "company": business.get("name", ""),
                    "niche": niche,
                    "linkedin_url": "",
                    "instagram_url": "",
                    "website": business.get("website", ""),
                    "email": "",
                    "source": business.get("source", "OpenStreetMap"),
                    "audit": "",
                    "score": None,
                    "pain_point": "",
                    "status": "New"
                }

                row = pd.Series(row, index=COLUMNS)

                key = get_duplicate_key(row)

                if key in seen_keys:
                    duplicate_count += 1
                    continue

                new_rows.append(row)
                seen_keys.add(key)

            if new_rows:

                new_data = pd.DataFrame(
                    new_rows,
                    columns=COLUMNS
                )

                updated_data = pd.concat(
                    [existing, new_data],
                    ignore_index=True
                )

                updated_data = updated_data[COLUMNS]

                updated_data.to_csv(
                    DATABASE_FILE,
                    index=False
                )

                st.session_state.leads = updated_data

            st.success(
                f"Added {len(new_rows)} new leads successfully!"
            )

            st.info(
                f"Duplicates skipped: {duplicate_count}"
            )

            st.rerun()


# ==========================================
# LEAD DATABASE
# ==========================================

elif page == "Lead Database":

    st.title("Lead Database")
    st.caption("Manage your saved business leads.")

    if leads.empty:

        st.info("Your lead database is currently empty.")

    else:

        st.write(f"Total records: **{len(leads)}**")

        st.divider()
        st.subheader("Business Details")

        lead_options = leads.index.tolist()

        selected_index = st.selectbox(
            "Select a business",
            options=lead_options,
            format_func=lambda i: (
                f"{leads.loc[i, 'company'] or leads.loc[i, 'name']} "
                f"— {leads.loc[i, 'niche']}"
            )
        )

        selected_lead = leads.loc[selected_index]

        st.divider()
        st.subheader("Website Intelligence")

        website_url = selected_lead["website"]

        if website_url and str(website_url).strip():

            if st.button(
                "Audit This Business Website",
                type="primary",
                use_container_width=True
            ):

                with st.spinner("Analyzing business website..."):

                    report = audit_website(str(website_url))

                if "error" in report:

                    st.error(report["error"])

                else:

                    audit_summary = (
                        f"SEO Issues: {report['total_seo_issues']} | "
                        f"Mobile Ready: {report['mobile_viewport']} | "
                        f"HTTP Status: {report['status_code']}"
                    )

                    updated_leads = st.session_state.leads.copy()

                    updated_leads.loc[
                        selected_index, "audit"
                    ] = audit_summary

                    updated_leads.to_csv(
                        DATABASE_FILE,
                        index=False
                    )

                    st.session_state.leads = updated_leads

                    st.success("Website audit completed and saved!")

                    st.metric(
                        "SEO Issues",
                        report["total_seo_issues"]
                    )

                    st.metric(
                        "HTTP Status",
                        report["status_code"]
                    )

                    st.write("**Website Title:**", report["title"])
                    st.write("**Meta Description:**", report["meta_description"])
                    st.write("**Mobile Viewport:**", report["mobile_viewport"])

                    st.write("**SEO Issues Found:**")

                    if report["seo_issues"]:

                        for issue in report["seo_issues"]:
                            st.warning(issue)

                    else:

                        st.success("No basic SEO issues detected.")

        else:

            st.info("No website URL available for this business.")

        # ==========================================
        # CONTACT INTELLIGENCE
        # ==========================================

        st.divider()
        st.subheader("Contact Intelligence")

        if website_url and str(website_url).strip():

            if st.button(
                "Find Business Email",
                use_container_width=True
            ):

                from agents.contact_intelligence_agent import (
                    ContactIntelligenceAgent
                )

                with st.spinner("Searching public business contact pages..."):

                    agent = ContactIntelligenceAgent()
                    result = agent.run(str(website_url))

                if not result["success"]:

                    st.error(result["error"])

                elif result["emails_found"]:

                    st.success(
                        f"Found {result['total_emails']} public email(s)."
                    )

                    st.write("**Discovered Emails:**")

                    for email in result["emails_found"]:

                        st.write(f"- {email}")

                        st.caption(
                            f"Source: {result['email_sources'][email]}"
                        )

                    updated_leads = st.session_state.leads.copy()

                    existing_email = str(
                        updated_leads.loc[selected_index, "email"]
                    ).strip()

                    if not existing_email or existing_email.lower() == "nan":

                        updated_leads.loc[
                            selected_index, "email"
                        ] = result["emails_found"][0]

                        updated_leads.to_csv(
                            DATABASE_FILE,
                            index=False
                        )

                        st.session_state.leads = updated_leads

                        st.success("Email saved to Lead Database!")

                    else:

                        st.info(
                            "An email already exists. "
                            "Existing email was not overwritten."
                        )

                else:

                    st.warning(
                        "No publicly listed email found on the checked pages."
                    )

        else:

            st.info("Add a website URL before searching for business emails.")

       
        # ==========================================
        # SOCIAL MEDIA INTELLIGENCE
        # ==========================================

        st.divider()
        st.subheader("Social Media Intelligence")

        social_business_name = str(
            selected_lead["company"]
            if pd.notna(selected_lead["company"])
            and str(selected_lead["company"]).strip()
            else selected_lead["name"]
        ).strip()

        social_city = st.text_input(
            "Business City",
            value="Gurgaon",
            key="social_media_city"
        )

        if st.button(
            "Find Social Media Profiles",
            use_container_width=True
        ):

            from agents.social_media_finder_agent import (
                SocialMediaFinderAgent
            )

            with st.spinner("Searching public social media profiles..."):

                agent = SocialMediaFinderAgent()

                result = agent.find_profiles(
                    social_business_name,
                    social_city
                )

            if not result["success"]:

                st.error(result["error"])

            else:

                profiles = result["profiles"]

                # ==========================================
                # SAVE HIGH-CONFIDENCE PROFILES
                # ==========================================

                updated_leads = st.session_state.leads.copy()

                saved_profiles = []

                platform_columns = {
                    "linkedin": "linkedin_url",
                    "instagram": "instagram_url"
                }

                for platform, column in platform_columns.items():

                    # Preserve existing manually added URLs
                    existing_url = str(
                        updated_leads.loc[selected_index, column]
                    ).strip()

                    if existing_url and existing_url.lower() != "nan":
                        continue

                    platform_profiles = profiles.get(platform, [])

                    for profile in platform_profiles:

                        confidence = int(
                            profile.get("confidence_score", 0)
                        )

                        profile_url = str(
                            profile.get("url", "")
                        ).strip()

                        if confidence < 70 or not profile_url:
                            continue

                        # Verify the expected platform domain
                        if platform == "linkedin" and "linkedin.com" not in profile_url.lower():
                            continue

                        if platform == "instagram" and "instagram.com" not in profile_url.lower():
                            continue

                        updated_leads.loc[
                            selected_index, column
                        ] = profile_url

                        saved_profiles.append(platform.title())

                        break

                if saved_profiles:

                    updated_leads.to_csv(
                        DATABASE_FILE,
                        index=False
                    )

                    st.session_state.leads = updated_leads

                    st.success(
                        "Saved high-confidence profiles: "
                        + ", ".join(saved_profiles)
                    )

                else:

                    st.info(
                        "No new high-confidence LinkedIn or Instagram "
                        "profiles were saved. Existing URLs were preserved."
                    )

                # ==========================================
                # DISPLAY SEARCH RESULTS
                # ==========================================

                for platform, platform_profiles in profiles.items():

                    st.markdown(f"### {platform.title()}")

                    if not platform_profiles:

                        st.info("No matching profile found.")
                        continue

                    for profile in platform_profiles:

                        st.write(f"**{profile['title']}**")

                        st.markdown(
                            f"[Open Profile]({profile['url']})"
                        )

                        st.caption(
                            f"Confidence estimate: "
                            f"{profile['confidence_score']}% — "
                            f"{profile['verification']}"
                        )

                        if profile["snippet"]:
                            st.write(profile["snippet"])

                        st.divider()


        # ==========================================
        # AI LEAD SCORING
        # ==========================================

        st.divider()
        st.subheader("🤖 AI Lead Intelligence")
        st.caption("Use AI to evaluate this business for TUSDIO.")

        if st.button(
            "Generate AI Lead Score",
            type="primary",
            use_container_width=True,
            key="generate_ai_lead_score"
        ):

            from agents.ai_lead_scoring_agent import AILeadScoringAgent

            lead_data = {
                "company": str(selected_lead["company"]),
                "niche": str(selected_lead["niche"]),
                "website": str(selected_lead["website"]),
                "audit": str(selected_lead["audit"])
            }

            with st.spinner("AI is analysing this business..."):

                agent = AILeadScoringAgent()
                result = agent.score_lead(lead_data)

            if not result["success"]:

                st.error(f"AI scoring failed: {result['error']}")

            else:

                ai_result = result["result"]

                updated_leads = st.session_state.leads.copy()

                updated_leads.loc[
                    selected_index, "score"
                ] = ai_result["score"]

                updated_leads.loc[
                    selected_index, "pain_point"
                ] = ai_result["pain_point"]

                updated_leads.to_csv(
                    DATABASE_FILE,
                    index=False
                )

                st.session_state.leads = updated_leads

                st.success("AI lead analysis completed and saved!")

                st.metric(
                    "AI Lead Score",
                    f"{ai_result['score']}/100"
                )

                st.write("**Potential Pain Point**")
                st.write(ai_result["pain_point"])

                st.write("**AI Analysis**")
                st.write(ai_result["reason"])

                st.write("**Recommended Action for TUSDIO**")
                st.info(ai_result["recommendation"])

                st.caption(
                    "AI-generated assessment based on the available lead information. "
                    "Review before making business decisions."
                )

        # ==========================================
        # BUSINESS DETAILS
        # ==========================================

        col1, col2 = st.columns(2)

        with col1:

            st.write("**Business:**", selected_lead["company"])
            st.write("**Contact Name:**", selected_lead["name"])
            st.write("**Category:**", selected_lead["niche"])
            st.write("**Website:**", selected_lead["website"])
            st.write("**Email:**", selected_lead["email"])

        with col2:

            st.write("**LinkedIn:**", selected_lead["linkedin_url"])
            st.write("**Instagram:**", selected_lead["instagram_url"])
            st.write("**Source:**", selected_lead["source"])
            st.write("**Lead Score:**", selected_lead["score"])
            st.write("**Status:**", selected_lead["status"])
            st.write("**Pain Point:**", selected_lead["pain_point"])

        st.divider()
        st.subheader("All Leads")

        st.dataframe(
            st.session_state.leads,
            use_container_width=True,
            hide_index=True
        )

        csv = st.session_state.leads[COLUMNS].to_csv(
            index=False
        ).encode("utf-8")

        st.download_button(
            "Export Leads to CSV",
            data=csv,
            file_name="tusdio_leads.csv",
            mime="text/csv",
            use_container_width=True
        )
