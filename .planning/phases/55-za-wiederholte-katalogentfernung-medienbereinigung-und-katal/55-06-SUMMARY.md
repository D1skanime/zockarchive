# Plan 55-06 Summary

## Result

The API Nginx location continues to disable request and response buffering and
now explicitly uses a 300-second downstream send timeout for long streamed
downloads. The application also sends `X-Accel-Buffering: no`; no proxy cache
or internal cached ZIP redirect is used by the attachment route.

All 18 ROM locale files now describe a normal folder download as a ZIP archive
that preserves the folder structure and must be extracted. Each keeps the
existing honest limit that ZockArchive cannot confirm browser completion or
checksum equality. No dialog structure, queue or Storybook scenario changed,
because the existing standard-delivery selection already chooses the attachment
for folder sources.
