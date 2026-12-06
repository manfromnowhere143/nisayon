# Identity candidate recovery verification — 6 December 2026

Supersedes the publication-blocker diagnosis in
`ui-20261206-search-identity.md`; the implementation and scientific limits remain.

Application source `e7f04cf648d1d4da612f2647baac3e785e5c9985` is clean. The exact
candidate receipt is
`41f44bb2f4071dc5a1b19338a56f16fadb58f355d971b4433dc4c5aa3b676281`.
The package passes 357 checks, and the package/cinematic suite passes 23 tests.
An additional 24 Chromium states cover all four public pages at desktop, mobile
and narrow widths with JavaScript enabled and disabled: no runtime errors or
horizontal overflow; canonical URLs and company copy agree. Mobile About and
the no-JavaScript opening were inspected visually. This is laboratory evidence,
not physical-device accessibility or real-user Core Web Vitals.

The publisher's missing historical admission and archive are recoverable from
its own committed Git revision. All 74 implementation pins still match. A bounded
recovery probe held the existing publisher lock, restored only those exact
missing bytes temporarily and ran the existing runtime/source validation. It
passed, but its computed publication fingerprint differs from the last published
one. The probe therefore removed only its temporary restorations before releasing
the lock. It did not invoke publication, alter configuration, change pins, or
leave an automatic release enabled. Raw receipts remain private.

The identity-only package is ready for a finite release preserving the retained
runtime/evidence. Do not equate this with requalification of automatic scientific
publication. Its admission, source fingerprint and future source updates remain
the publisher owner's separate boundary. No scientific result was recomputed or
promoted by this identity work. The documentation successor does not change the
application bytes of the candidate above.
