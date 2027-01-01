// Copy button for code blocks made by blog/templatetags/stegode_text.py.
// One click listener on the page handles every button, including new comments.
(function () {
    function copyText(text) {
        if (navigator.clipboard && window.isSecureContext) {
            return navigator.clipboard.writeText(text);
        }
        // Older browsers, or pages not served over https.
        return new Promise(function (resolve, reject) {
            var box = document.createElement('textarea');
            box.value = text;
            box.setAttribute('readonly', '');
            box.style.position = 'fixed';
            box.style.opacity = '0';
            document.body.appendChild(box);
            box.select();
            try {
                document.execCommand('copy') ? resolve() : reject(new Error('copy failed'));
            } catch (err) {
                reject(err);
            } finally {
                document.body.removeChild(box);
            }
        });
    }

    document.addEventListener('click', function (event) {
        var button = event.target.closest('.code-copy');
        if (!button) return;
        var block = button.closest('.code-block');
        var code = block && block.querySelector('pre code');
        if (!code) return;

        copyText(code.textContent).then(
            function () {
                button.textContent = 'Copied!';
                button.setAttribute('aria-label', 'Code copied');
                setTimeout(function () {
                    button.textContent = 'Copy';
                    button.setAttribute('aria-label', 'Copy code');
                }, 1500);
            },
            function () {
                button.textContent = 'Press Ctrl+C';
                button.setAttribute('aria-label', 'Copy failed, select the code and copy it yourself');
                setTimeout(function () {
                    button.textContent = 'Copy';
                    button.setAttribute('aria-label', 'Copy code');
                }, 1500);
            }
        );
    });
})();
