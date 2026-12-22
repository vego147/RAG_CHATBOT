
(function () {
    const script = document.currentScript;

    const api = (script?.dataset.apiUrl || '').replace(/\/$/, '');

    const cssUrl =
        script?.dataset.cssUrl ||
        (script?.src ? new URL('widget.css', script.src).href : null);

    if (cssUrl) {
        const link = document.createElement('link');
        link.rel = 'stylesheet';
        link.href = cssUrl;
        document.head.append(link);
    }

    // Launcher
    const launcher = document.createElement('button');
    launcher.className = 'rag-support-launcher';
    launcher.type = 'button';
    launcher.textContent = 'Chat with us';

    // Chat panel
    const panel = document.createElement('section');
    panel.className = 'rag-support-panel';

    panel.innerHTML = `
        <div class="rag-support-head">Customer Support</div>

        <div class="rag-support-messages" aria-live="polite"></div>

        <form class="rag-support-form">
            <input
                name="question"
                maxlength="2000"
                placeholder="Type your question..."
                required
            >
            <button type="submit">Send</button>
        </form>

        <form class="rag-support-fallback">
            <strong>
                We could not find a reliable answer.
                Leave your email and our team can follow up.
            </strong>

            <input
                name="email"
                type="email"
                placeholder="Your email address"
                required
            >

            <button type="submit">Send enquiry</button>

            <div class="rag-support-error"></div>
        </form>
    `;

    document.body.append(launcher, panel);

    const messages = panel.querySelector('.rag-support-messages');
    const chatForm = panel.querySelector('.rag-support-form');
    const fallback = panel.querySelector('.rag-support-fallback');

    let lastQuestion = '';

    // Display chat messages and grouped references
    function addMessage(text, role, sources = []) {
        const node = document.createElement('div');
        node.className = `rag-support-message ${role}`;

        // Message identity
        const identity = document.createElement('div');
        identity.className = `rag-support-identity ${role}`;

        if (role === 'bot') {
            const avatar = document.createElement('span');
            avatar.className = 'rag-support-avatar';

            avatar.innerHTML = `
                <svg viewBox="0 0 24 24" fill="none"
                     stroke="currentColor" stroke-width="1.8"
                     stroke-linecap="round" stroke-linejoin="round">
                    <path d="M12 3l1.9 5.8L20 11l-6.1 2.2L12 19l-1.9-5.8L4 11l6.1-2.2L12 3z"/>
                    <path d="M19 14l1 2.5 2 1-2 1-1 2.5-1-2.5-2-1 2-1 1-2.5z"/>
                </svg>
            `;

            const name = document.createElement('span');
            name.textContent = 'AI Assistant';

            identity.append(avatar, name);
        } else {
            identity.textContent = 'You';
        }

        node.append(identity);

        // Message content
        const content = document.createElement('div');
        content.className = 'rag-support-answer';
        content.textContent = text;

        node.append(content);

        // Reference sources
        if (Array.isArray(sources) && sources.length > 0) {
            const groupedSources = new Map();

            sources.forEach(source => {
                if (
                    !source ||
                    typeof source.document !== 'string'
                ) {
                    return;
                }

                const documentName = source.document;

                if (!groupedSources.has(documentName)) {
                    groupedSources.set(documentName, new Set());
                }

                const pages = groupedSources.get(documentName);

                // Support grouped pages and legacy single-page responses.
                if (Array.isArray(source.pages)) {
                    source.pages.forEach(page => {
                        if (page !== null && page !== undefined) {
                            pages.add(String(page));
                        }
                    });
                } else if (
                    source.page !== null &&
                    source.page !== undefined
                ) {
                    pages.add(String(source.page));
                }
            });

            if (groupedSources.size > 0) {
                const sourceSection = document.createElement('div');
                sourceSection.className = 'rag-support-sources';

                const heading = document.createElement('div');
                heading.className = 'rag-support-sources-heading';

                heading.innerHTML = `
                    <svg viewBox="0 0 24 24" fill="none"
                         stroke="currentColor" stroke-width="1.8"
                         stroke-linecap="round" stroke-linejoin="round">
                        <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
                        <path d="M14 2v6h6M8 13h8M8 17h8"/>
                    </svg>
                    <span>Reference sources</span>
                `;

                const count = document.createElement('span');
                count.className = 'rag-support-source-count';
                count.textContent = groupedSources.size;

                heading.append(count);
                sourceSection.append(heading);

                // Render one entry per document
                groupedSources.forEach((pages, documentName) => {
                    const item = document.createElement('div');
                    item.className = 'rag-support-source-item';

                    const icon = document.createElement('span');
                    icon.className = 'rag-support-source-file-icon';

                    icon.innerHTML = `
                        <svg viewBox="0 0 24 24" fill="none"
                             stroke="currentColor" stroke-width="1.7"
                             stroke-linecap="round" stroke-linejoin="round">
                            <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
                            <path d="M14 2v6h6M8 13h8M8 17h5"/>
                        </svg>
                    `;

                    const details = document.createElement('div');
                    details.className = 'rag-support-source-details';

                    const documentLabel = document.createElement('div');
                    documentLabel.className = 'rag-support-source-name';
                    documentLabel.textContent = documentName;

                    details.append(documentLabel);

                    if (pages.size > 0) {
                        const pageLabel = document.createElement('span');
                        pageLabel.className = 'rag-support-source-page';

                        const sortedPages = [...pages].sort((a, b) => {
                            const numA = Number(a);
                            const numB = Number(b);

                            if (Number.isFinite(numA) && Number.isFinite(numB)) {
                                return numA - numB;
                            }

                            return a.localeCompare(b);
                        });

                        pageLabel.textContent =
                            `Pages ${sortedPages.join(', ')}`;

                        details.append(pageLabel);
                    }

                    item.append(icon, details);
                    sourceSection.append(item);
                });

                node.append(sourceSection);
            }
        }

        messages.append(node);
        messages.scrollTop = messages.scrollHeight;
    }

    // Toggle chat panel
    launcher.onclick = () => {
        panel.classList.toggle('open');
    };

    // Initial greeting
    addMessage('Hello! How can I help you today?', 'bot');

    // Chat submission
    chatForm.onsubmit = async (e) => {
        e.preventDefault();

        const question = chatForm.question.value.trim();

        if (!question) return;

        lastQuestion = question;

        addMessage(question, 'user');

        chatForm.question.value = '';

        const sendButton = chatForm.querySelector('button');
        sendButton.disabled = true;

        fallback.classList.remove('show');

        try {
            const response = await fetch(`${api}/chat`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ question })
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(
                    data.detail || 'Support service unavailable.'
                );
            }

            addMessage(
                data.answer,
                'bot',
                data.sources || []
            );

            if (data.status === 'insufficient_context') {
                fallback.classList.add('show');
            }

        } catch (err) {
            addMessage(
                'Sorry, the support service is temporarily unavailable. Please try again later.',
                'bot'
            );

        } finally {
            sendButton.disabled = false;
        }
    };

    // Fallback email submission
    fallback.onsubmit = async (e) => {
        e.preventDefault();

        const email = fallback.email.value.trim();

        const error = fallback.querySelector('.rag-support-error');
        error.textContent = '';

        try {
            const response = await fetch(`${api}/inquiries`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    email,
                    question: lastQuestion
                })
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(
                    data.detail || 'Could not submit your enquiry.'
                );
            }

            addMessage(
                'Thank you. Your question has been sent to our support team for follow-up.',
                'bot'
            );

            fallback.classList.remove('show');
            fallback.reset();

        } catch (err) {
            error.textContent = err.message;
        }
    };

})();
