
const list = document.getElementById('song-list');
const audio = document.getElementById('audio-player');
const playPause = document.getElementById('play-pause');
const stop = document.getElementById('stop-song');
const audioStatus = document.getElementById('audio-status');
const camera = document.getElementById('camera-feed');
const cameraMessage = document.getElementById('camera-message');

let selected = null;


// ========================================
// AUDIO STATUS
// ========================================

function showAudioMessage(message = '') {
    audioStatus.textContent = message;
    audioStatus.hidden = !message;
}


// ========================================
// SELECTING A SONG
// ========================================

function selectSong(track, button) {

    if (selected === track.file) return;

    audio.pause();

    selected = track.file;

    audio.src = '/songs/' + encodeURIComponent(track.file);

    list.querySelectorAll('button').forEach(item => {
        item.setAttribute(
            'aria-pressed',
            String(item === button)
        );
    });

    playPause.disabled = false;
    stop.disabled = false;

    playPause.textContent = '▶ Start';

    showAudioMessage();
}


// ========================================
// LOADING SONGS FROM PYTHON
// ========================================

async function loadSongs() {

    try {

        const response = await fetch('/api/songs');

        if (!response.ok) {
            throw new Error('Song list unavailable');
        }

        const tracks = await response.json();

        list.replaceChildren();

        if (!tracks.length) {

            const empty = document.createElement('p');

            empty.className = 'empty-list';

            empty.textContent =
                'Add audio files to the songs folder, then reload.';

            list.append(empty);

            return;
        }

        tracks.forEach(track => {

            // Create the song card

            const button = document.createElement('button');

            button.type = 'button';
            button.className = 'song-item';
            button.setAttribute('aria-pressed', 'false');


            // Create the song icon

            const cover = document.createElement('span');

            cover.className = 'song-cover';
            cover.textContent = '♫';

            cover.setAttribute('aria-hidden', 'true');


            // Create the song information

            const info = document.createElement('span');

            info.className = 'song-info';

            const title = document.createElement('strong');

            title.textContent = track.title;

            const artist = document.createElement('small');

            artist.textContent = track.artist;


            // Put everything together

            info.append(title, artist);

            button.append(cover, info);


            // Select song when clicked

            button.addEventListener('click', () => {
                selectSong(track, button);
            });

            list.append(button);

        });

    } catch (error) {

        showAudioMessage(
            'Could not load songs. Open this page through Flask.'
        );

    }
}


// ========================================
// START AND PAUSE BUTTON
// ========================================

playPause.addEventListener('click', async () => {

    if (selected === null) return;

    if (!audio.paused) {

        audio.pause();

        return;
    }

    try {

        await audio.play();

        showAudioMessage();

    } catch (error) {

        if (error.name !== 'AbortError') {

            showAudioMessage(
                'Could not play this audio file.'
            );

        }

    }

});


// ========================================
// STOP BUTTON
// ========================================

stop.addEventListener('click', () => {

    audio.pause();

    if (audio.readyState > 0) {
        audio.currentTime = 0;
    }

    playPause.textContent = '▶ Start';

});


// ========================================
// UPDATE BUTTON TEXT
// ========================================

audio.addEventListener('play', () => {
    playPause.textContent = 'Ⅱ Pause';
});

audio.addEventListener('pause', () => {
    playPause.textContent = '▶ Start';
});

audio.addEventListener('ended', () => {
    playPause.textContent = '▶ Start';
});


// ========================================
// CAMERA PREVIEW
// ========================================

function openCamera() {

    cameraMessage.textContent = 'Opening camera…';

    cameraMessage.hidden = false;
    camera.hidden = true;

    camera.src = '/video_feed?t=' + Date.now();

}

camera.addEventListener('load', () => {

    camera.hidden = false;
    cameraMessage.hidden = true;

});

camera.addEventListener('error', () => {

    if (!camera.hasAttribute('src')) return;

    camera.hidden = true;
    cameraMessage.hidden = false;

    cameraMessage.textContent =
        'Camera unavailable. Close other camera apps and reload.';

});


// ========================================
// DISCONNECT WHEN LEAVING THE PAGE
// ========================================

window.addEventListener('pagehide', () => {

    camera.removeAttribute('src');

    audio.pause();

});

window.addEventListener('pageshow', event => {

    if (event.persisted) {
        openCamera();
    }

});


// ========================================
// START EVERYTHING
// ========================================

loadSongs();
openCamera();
