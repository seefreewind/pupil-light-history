# New melanopic model equations --------------------------------------------

predict_bounded_melanopic <- function(m_edi_lux, age_years, coefficients,
                                      age_reference = 30) {
  required <- c("D_bright_30", "A_30", "beta_bright", "beta_A", "E50", "gamma")
  if (!all(required %in% names(coefficients))) {
    stop(sprintf("coefficients must contain: %s", paste(required, collapse = ", ")))
  }
  if (any(m_edi_lux <= 0, na.rm = TRUE)) stop("m_edi_lux must be greater than zero")
  z <- (age_years - age_reference) / 10
  coefficients[["D_bright_30"]] + coefficients[["beta_bright"]] * z +
    (coefficients[["A_30"]] + coefficients[["beta_A"]] * z) /
      (1 + (m_edi_lux / coefficients[["E50"]])^coefficients[["gamma"]])
}

predict_bounded_reduced <- function(m_edi_lux, age_years, coefficients,
                                    age_reference = 30) {
  required <- c("D_bright_30", "A_30", "beta_age", "E50", "gamma")
  if (!all(required %in% names(coefficients))) {
    stop(sprintf("coefficients must contain: %s", paste(required, collapse = ", ")))
  }
  if (any(m_edi_lux <= 0, na.rm = TRUE)) stop("m_edi_lux must be greater than zero")
  z <- (age_years - age_reference) / 10
  coefficients[["D_bright_30"]] + coefficients[["beta_age"]] * z +
    coefficients[["A_30"]] /
      (1 + (m_edi_lux / coefficients[["E50"]])^coefficients[["gamma"]])
}

reparameterize_bounded_age <- function(coefficients, old_reference = 30,
                                       new_reference = 40) {
  shift_decades <- (new_reference - old_reference) / 10
  out <- coefficients
  out[["D_bright_30"]] <- coefficients[["D_bright_30"]] +
    coefficients[["beta_bright"]] * shift_decades
  out[["A_30"]] <- coefficients[["A_30"]] +
    coefficients[["beta_A"]] * shift_decades
  out
}

bounded_equation_text <- function(coef, digits = 4) {
  v <- round(coef[c("D_bright_30", "beta_bright", "A_30", "beta_A", "E50", "gamma")], digits)
  sprintf(
    "D(E,a) = %g %s %g z + (%g %s %g z) / [1 + (E/%g)^%g], z=(a-30)/10",
    v[1], if (v[2] < 0) "-" else "+", abs(v[2]), v[3],
    if (v[4] < 0) "-" else "+", abs(v[4]), v[5], v[6]
  )
}

