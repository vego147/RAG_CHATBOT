(function(){
  const script=document.currentScript;const api=(script?.dataset.apiUrl||'').replace(/\/$/,'');const cssUrl=script?.dataset.cssUrl||(script?.src?new URL('widget.css',script.src).href:null);
  if(cssUrl){const link=document.createElement('link');link.rel='stylesheet';link.href=cssUrl;document.head.append(link)}
  const launcher=document.createElement('button');launcher.className='rag-support-launcher';launcher.type='button';launcher.textContent='Chat with us';
  const panel=document.createElement('section');panel.className='rag-support-panel';panel.innerHTML='<div class="rag-support-head">Customer Support</div><div class="rag-support-messages" aria-live="polite"></div><form class="rag-support-form"><input name="question" maxlength="2000" placeholder="Type your question..." required><button type="submit">Send</button></form><form class="rag-support-fallback"><strong>We could not find a reliable answer. Leave your email and our team can follow up.</strong><input name="email" type="email" placeholder="Your email address" required><button type="submit">Send enquiry</button><div class="rag-support-error"></div></form>';
  document.body.append(launcher,panel);const messages=panel.querySelector('.rag-support-messages');const chatForm=panel.querySelector('.rag-support-form');const fallback=panel.querySelector('.rag-support-fallback');let lastQuestion='';
  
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

    // Sources
    if (sources.length) {
        const uniqueSources = [];
        const seen = new Set();

        sources.forEach(source => {
            const key = JSON.stringify([
                source.document,
                source.page ?? null
            ]);

            if (!seen.has(key)) {
                seen.add(key);
                uniqueSources.push(source);
            }
        });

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
        count.textContent = uniqueSources.length;

        heading.append(count);
        sourceSection.append(heading);

        uniqueSources.forEach(source => {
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

            const documentName = document.createElement('div');
            documentName.className = 'rag-support-source-name';
            documentName.textContent = source.document;

            details.append(documentName);

            if (source.page) {
                const page = document.createElement('span');
                page.className = 'rag-support-source-page';
                page.textContent = `Page ${source.page}`;
                details.append(page);
            }

            item.append(icon, details);
            sourceSection.append(item);
        });

        node.append(sourceSection);
    }

    messages.append(node);
    messages.scrollTop = messages.scrollHeight;
}

  // function addMessage(text,role,sources=[]){const node=document.createElement('div');node.className=`rag-support-message ${role}`;node.textContent=text;if(sources.length){const cite=document.createElement('div');cite.className='rag-support-sources';cite.textContent='Sources: '+sources.map(s=>s.page?`${s.document}, page ${s.page}`:s.document).join('; ');node.append(cite)}messages.append(node);messages.scrollTop=messages.scrollHeight}
  launcher.onclick=()=>panel.classList.toggle('open');addMessage('Hello! How can I help you today?','bot');
  chatForm.onsubmit=async(e)=>{e.preventDefault();const question=chatForm.question.value.trim();if(!question)return;lastQuestion=question;addMessage(question,'user');chatForm.question.value='';chatForm.querySelector('button').disabled=true;fallback.classList.remove('show');try{const response=await fetch(`${api}/chat`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({question})});const data=await response.json();if(!response.ok)throw new Error(data.detail||'Support service unavailable.');addMessage(data.answer,'bot',data.sources||[]);if (data.status === 'insufficient_context') {
    fallback.classList.add('show');
}}catch(err){addMessage('Sorry, the support service is temporarily unavailable. Please try again later.','bot')}finally{chatForm.querySelector('button').disabled=false}};
  fallback.onsubmit=async(e)=>{e.preventDefault();const email=fallback.email.value.trim();const error=fallback.querySelector('.rag-support-error');error.textContent='';try{const response=await fetch(`${api}/inquiries`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({email,question:lastQuestion})});const data=await response.json();if(!response.ok)throw new Error(data.detail||'Could not submit your enquiry.');addMessage('Thank you. Your question has been sent to our support team for follow-up.','bot');fallback.classList.remove('show');fallback.reset()}catch(err){error.textContent=err.message}};
})();
