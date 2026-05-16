/**
 * Password utilities – compatible with Flask/Werkzeug hashes.
 *
 * Werkzeug format: "pbkdf2:sha256:<iterations>$<salt>$<hash>"
 * We verify these for existing users and use bcrypt for new registrations.
 */
const crypto = require('crypto');
const bcrypt = require('bcryptjs');

/**
 * Verify a password against a stored hash.
 * Supports both Werkzeug pbkdf2 and bcrypt formats.
 */
async function verifyPassword(storedHash, password) {
  // Bcrypt hash (from mobile registrations)
  if (storedHash.startsWith('$2a$') || storedHash.startsWith('$2b$')) {
    return bcrypt.compare(password, storedHash);
  }

  // Werkzeug pbkdf2:sha256 hash (from Flask registrations)
  if (storedHash.startsWith('pbkdf2:')) {
    return verifyWerkzeug(storedHash, password);
  }

  // scrypt hash (Werkzeug >=2.4 default)
  if (storedHash.startsWith('scrypt:')) {
    return verifyWerkzeugScrypt(storedHash, password);
  }

  return false;
}

/**
 * Verify Werkzeug pbkdf2:sha256 hash.
 * Format: "pbkdf2:sha256:<iterations>$<salt>$<hash>"
 */
function verifyWerkzeug(storedHash, password) {
  try {
    // Parse: "method$salt$hash" where method = "pbkdf2:sha256:600000"
    const parts = storedHash.split('$');
    if (parts.length !== 3) return false;

    const [methodPart, salt, expectedHash] = parts;
    const methodParts = methodPart.split(':');
    // methodParts = ["pbkdf2", "sha256", "600000"]
    const algo = methodParts[1] || 'sha256';
    const iterations = parseInt(methodParts[2] || '600000', 10);

    const derivedKey = crypto.pbkdf2Sync(password, salt, iterations, 32, algo);
    const derivedHex = derivedKey.toString('hex');

    return derivedHex === expectedHash;
  } catch (err) {
    console.error('[PASSWORD] Werkzeug verify error:', err.message);
    return false;
  }
}

/**
 * Verify Werkzeug scrypt hash (Werkzeug >=2.4).
 * Format: "scrypt:32768:8:1$<salt>$<hash>"
 */
function verifyWerkzeugScrypt(storedHash, password) {
  try {
    const parts = storedHash.split('$');
    if (parts.length !== 3) return false;

    const [methodPart, salt, expectedHash] = parts;
    const paramParts = methodPart.replace('scrypt:', '').split(':');
    const n = parseInt(paramParts[0] || '32768', 10);
    const r = parseInt(paramParts[1] || '8', 10);
    const p = parseInt(paramParts[2] || '1', 10);

    // maxmem must exceed 128*N*r bytes; Werkzeug default (N=32768,r=8) needs 32 MB
    const maxmem = 128 * n * r * 2; // 2x the minimum to be safe
    const derivedKey = crypto.scryptSync(password, salt, 64, { N: n, r, p, maxmem });
    const derivedHex = derivedKey.toString('hex');

    return derivedHex === expectedHash;
  } catch (err) {
    console.error('[PASSWORD] Scrypt verify error:', err.message);
    return false;
  }
}

/**
 * Hash a new password with bcrypt.
 */
async function hashPassword(password) {
  const salt = await bcrypt.genSalt(12);
  return bcrypt.hash(password, salt);
}

module.exports = { verifyPassword, hashPassword };
