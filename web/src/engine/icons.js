// Stand-ins for the SF Symbols the desktop app uses, which may not leave Apple's systems. Each is drawn with the
// current fill in a box 24 on a side.
const TAU = Math.PI * 2;

function polygon(c, ...at) {
    c.beginPath();
    for (let i = 0; i < at.length; i += 2) c.lineTo(at[i], at[i + 1]);
    c.closePath();
    // The stroke rounds the corners.
    c.lineJoin = 'round';
    c.lineWidth = 1.6;
    c.fill();
    c.stroke();
}
const bar = (c, x, w) => { c.beginPath(); c.roundRect(x, 4, w, 16, 1.2); c.fill(); };
const right = (c, x, w) => polygon(c, x + 0.8, 5, x + w - 0.8, 12, x + 0.8, 19);
const mirrored = (draw) => (c) => { c.translate(24, 0); c.scale(-1, 1); draw(c); };
const cut = (c, draw) => { c.save(); c.globalCompositeOperation = 'destination-out'; draw(); c.restore(); };
const dot = (c, x, y, r) => { c.beginPath(); c.arc(x, y, r, 0, TAU); c.fill(); };

const toEnd = (c) => { right(c, 4, 12); bar(c, 17.2, 3); };
const oneOn = (c) => { bar(c, 4, 3); right(c, 9, 12); };
const sidebar = (c) => {
    c.beginPath();
    c.roundRect(2.8, 4.4, 18.4, 15.2, 2.4);
    c.moveTo(9.2, 4.4);
    c.lineTo(9.2, 19.6);
    for (const y of [8.2, 11.4, 14.6]) {
        c.moveTo(5.0, y);
        c.lineTo(7.4, y);
    }
    c.lineWidth = 1.8;
    c.lineCap = c.lineJoin = 'round';
    c.stroke();
};

const line = (c, width, ...paths) => {
    c.beginPath();
    for (const [x, y, ...rest] of paths) {
        c.moveTo(x, y);
        for (let i = 0; i < rest.length; i += 2) c.lineTo(rest[i], rest[i + 1]);
    }
    c.lineWidth = width;
    c.lineCap = c.lineJoin = 'round';
    c.stroke();
};

export const ICONS = {
    'arrow.uturn.backward': (c) => {
        line(c, 2.2, [8.4, 4.6, 4.2, 8.8, 8.4, 13]);
        c.beginPath();
        c.moveTo(4.6, 8.8);
        c.lineTo(14.6, 8.8);
        c.arc(14.6, 13.8, 5, -Math.PI / 2, Math.PI / 2);
        c.lineTo(9.4, 18.8);
        c.stroke();
    },
    viewfinder: (c) => line(c, 2, [4, 8.4, 4, 4, 8.4, 4], [15.6, 4, 20, 4, 20, 8.4], [20, 15.6, 20, 20, 15.6, 20], [8.4, 20, 4, 20, 4, 15.6]),
    'sidebar.left': sidebar,
    'sidebar.right': mirrored(sidebar),
    'chevron.left.forwardslash.chevron.right': (c) => {
        c.beginPath();
        c.moveTo(8.2, 7.6); c.lineTo(3.6, 12); c.lineTo(8.2, 16.4);
        c.moveTo(13.8, 6.2); c.lineTo(10.2, 17.8);
        c.moveTo(15.8, 7.6); c.lineTo(20.4, 12); c.lineTo(15.8, 16.4);
        c.lineWidth = 2.0;
        c.lineCap = c.lineJoin = 'round';
        c.stroke();
    },
    'text.alignleft': (c) => {
        for (const [y, w] of [[5.2, 17.2], [9.6, 12.2], [14.0, 16.0], [18.4, 10.4]]) {
            c.beginPath();
            c.roundRect(3.4, y, w, 2.0, 1.0);
            c.fill();
        }
    },
    'circle.fill': (c) => dot(c, 12, 12, 7),
    'checkmark.circle.fill': (c) => {
        dot(c, 12, 12, 10);
        cut(c, () => {
            c.beginPath();
            c.moveTo(7.4, 12.4);
            c.lineTo(10.8, 15.8);
            c.lineTo(16.6, 8.6);
            c.lineWidth = 2.4;
            c.lineCap = c.lineJoin = 'round';
            c.stroke();
        });
    },
    'exclamationmark.triangle.fill': (c) => {
        polygon(c, 12, 3.4, 21.6, 20, 2.4, 20);
        cut(c, () => {
            c.beginPath();
            c.roundRect(10.9, 8.6, 2.2, 6.4, 1.1);
            c.fill();
            dot(c, 12, 17.4, 1.3);
        });
    },
    'doc.fill': (c) => polygon(c, 6, 3.4, 13.6, 3.4, 18, 7.8, 18, 20.6, 6, 20.6),
    'play.fill': (c) => right(c, 6, 14),
    'pause.fill': (c) => { bar(c, 5.5, 4.6); bar(c, 13.9, 4.6); },
    'forward.end.fill': toEnd,
    'backward.end.fill': mirrored(toEnd),
    'forward.frame.fill': oneOn,
    'backward.frame.fill': mirrored(oneOn),
    'map.fill': (c) => {
        polygon(c, 2.8, 6, 7.4, 4, 7.4, 18, 2.8, 20);
        polygon(c, 9.6, 4, 14.4, 6, 14.4, 20, 9.6, 18);
        polygon(c, 16.6, 6, 21.2, 4, 21.2, 18, 16.6, 20);
    },
    'gearshape.fill': (c) => {
        c.beginPath();
        for (let i = 0; i < 8; i++) {
            for (const [r, turn] of [[7.6, -0.32], [10.6, -0.19], [10.6, 0.19], [7.6, 0.32]]) {
                const a = (i / 8) * TAU + turn;
                c.lineTo(12 + r * Math.cos(a), 12 + r * Math.sin(a));
            }
        }
        c.closePath();
        c.fill();
        cut(c, () => dot(c, 12, 12, 3.4));
    },
    'ladybug.fill': (c) => {
        c.lineWidth = 1.7;
        c.lineCap = 'round';
        c.beginPath();
        for (const [x0, y0, x1, y1] of [[8, 10, 3, 8], [7, 14, 2.4, 14], [8, 17, 3.6, 20.4]]) {
            c.moveTo(x0, y0); c.lineTo(x1, y1);
            c.moveTo(24 - x0, y0); c.lineTo(24 - x1, y1);
        }
        c.stroke();
        c.beginPath();
        c.arc(12, 6.4, 3.6, Math.PI, 0);
        c.fill();
        c.beginPath();
        c.ellipse(12, 14.6, 6, 7.4, 0, 0, TAU);
        c.fill();
        cut(c, () => {
            c.fillRect(11.4, 8.4, 1.2, 14);
            for (const x of [9, 15]) { dot(c, x, 12.6, 1.25); dot(c, x, 17, 1.25); }
        });
    },
};
