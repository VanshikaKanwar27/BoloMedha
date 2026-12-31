        )

    with col2:
        st.metric(
            "Subject confidence",
            f"{info['confidence'] * 100:.2f}%"
        )

        st.metric(
            "Chapter",
            info["chapter"]
        )

    st.caption(
        f"Chapter method: "
        f"{info['chapter_method']}"
    )

    st.info(
        "Difficulty prediction is experimental. "
        "The current model achieved 52.38% "
        "test accuracy."
    )

    if info["chapter_method"] == (
        "Qwen V3 zero-shot classifier"
    ):
        st.warning(
            "Qwen V3 was evaluated on a small "
            "30-question development dataset. "
            "Its predictions require further validation."
        )

    if info["chapter"] == "Uncertain chapter":
        st.warning(
            "The model could not select a valid "
            "chapter. Answer generation can still proceed."
        )


# =====================================================
# ANSWER GENERATION INTERFACE
# =====================================================

st.divider()

st.header("🤖 RoboVaani AI Answer Generation")

if "last_classification" in st.session_state:

    info = st.session_state[
        "last_classification"
    ]

    st.write("Question:")
    st.info(info["question"])

    if st.button("✨ Generate Answer"):

        try:
            with st.spinner(
                "Generating step-by-step answer..."
            ):

                answer = generate_answer(
                    info["question"],
                    info["subject"],
                    info["chapter"],
                    info["difficulty"],
                )

                st.session_state[
                    "generated_answer"
                ] = answer

        except requests.exceptions.RequestException:
            st.error(
                "Could not connect to Ollama. "
                "Check that the local model is running."
            )

        except Exception as error:
            st.error(
                f"Answer generation failed: {error}"
            )

    if "generated_answer" in st.session_state:

        st.subheader("AI Generated Answer")

        st.markdown(
            st.session_state["generated_answer"]
        )

        st.warning(
            "AI-generated answers may contain errors. "
            "Verify important facts and calculations."
        )

else:

    st.info(
        "First classify a question to enable "
        "AI answer generation."
    )


# =====================================================
# FOOTER
# =====================================================

st.divider()

st.caption(
    "RoboVaani Educational AI | "
    "DistilBERT + Logistic Regression + Qwen2.5"
)
