# Candidate-model fitting --------------------------------------------------

bounded_objective <- function(theta, data, reduced = FALSE) {
  if (reduced) {
    coef <- c(
      D_bright_30 = theta[1], A_30 = exp(theta[2]), beta_age = theta[3],
      E50 = exp(theta[4]), gamma = exp(theta[5])
    )
    pred <- predict_bounded_reduced(data$m_edi_lux, data$age_years, coef)
  } else {
    coef <- c(
      D_bright_30 = theta[1], A_30 = exp(theta[2]), beta_bright = theta[3],
      beta_A = theta[4], E50 = exp(theta[5]), gamma = exp(theta[6])
    )
    pred <- predict_bounded_melanopic(data$m_edi_lux, data$age_years, coef)
  }
  residual <- data$pupil_diameter_mm - pred
  loss <- weighted.mean(residual^2, data$participant_weight)
  # Keep predictions physiological throughout the observed training domain.
  violation <- pmax(1 - pred, 0)^2 + pmax(pred - 9, 0)^2
  z <- (range(data$age_years) - 30) / 10
  if (reduced) {
    amplitude <- rep(coef[["A_30"]], 2)
    bright <- coef[["D_bright_30"]] + coef[["beta_age"]] * z
  } else {
    amplitude <- coef[["A_30"]] + coef[["beta_A"]] * z
    bright <- coef[["D_bright_30"]] + coef[["beta_bright"]] * z
  }
  dark <- bright + amplitude
  boundary_violation <- pmax(-amplitude, 0)^2 + pmax(1 - bright, 0)^2 +
    pmax(bright - 9, 0)^2 + pmax(1 - dark, 0)^2 + pmax(dark - 9, 0)^2
  loss + 1e4 * mean(violation) + 1e4 * mean(boundary_violation)
}

bounded_loss <- function(theta, data, reduced = FALSE) {
  if (reduced) {
    coef <- c(D_bright_30 = theta[1], A_30 = exp(theta[2]),
      beta_age = theta[3], E50 = exp(theta[4]), gamma = exp(theta[5]))
    pred <- predict_bounded_reduced(data$m_edi_lux, data$age_years, coef)
  } else {
    coef <- c(D_bright_30 = theta[1], A_30 = exp(theta[2]),
      beta_bright = theta[3], beta_A = theta[4], E50 = exp(theta[5]),
      gamma = exp(theta[6]))
    pred <- predict_bounded_melanopic(data$m_edi_lux, data$age_years, coef)
  }
  weighted.mean((data$pupil_diameter_mm - pred)^2, data$participant_weight)
}

bounded_constraints <- function(theta, data, reduced = FALSE) {
  if (reduced) {
    coef <- c(D_bright_30 = theta[1], A_30 = exp(theta[2]),
      beta_age = theta[3], E50 = exp(theta[4]), gamma = exp(theta[5]))
  } else {
    coef <- c(D_bright_30 = theta[1], A_30 = exp(theta[2]),
      beta_bright = theta[3], beta_A = theta[4], E50 = exp(theta[5]),
      gamma = exp(theta[6]))
  }
  z <- (range(data$age_years) - 30) / 10
  if (reduced) {
    amplitude <- rep(coef[["A_30"]], 2)
    bright <- coef[["D_bright_30"]] + coef[["beta_age"]] * z
  } else {
    amplitude <- coef[["A_30"]] + coef[["beta_A"]] * z
    bright <- coef[["D_bright_30"]] + coef[["beta_bright"]] * z
  }
  dark <- bright + amplitude
  # nloptr uses g(theta) <= 0.
  c(-amplitude, 1 - bright, bright - 9, 1 - dark, dark - 9)
}

fit_bounded_model <- function(data, reduced = FALSE, n_starts = 6L,
                              seed = 20260731L) {
  required <- c("m_edi_lux", "age_years", "pupil_diameter_mm", "participant_weight")
  if (!all(required %in% names(data))) stop("Training data lack required columns")
  d <- data[stats::complete.cases(data[required]), , drop = FALSE]
  if (nrow(d) < 20L) stop("Too few complete rows to fit bounded model")
  log_mid <- log(stats::median(d$m_edi_lux))
  if (reduced) {
    starts <- rbind(
      c(2.2, log(4), -0.15, log_mid, log(0.7)),
      c(2.5, log(3.5), -0.10, log(100), log(1)),
      c(2.0, log(5), -0.20, log(30), log(0.5))
    )
    lower <- c(1, log(0.01), -1.5, log(0.01), log(0.03))
    upper <- c(7, log(8), 1.5, log(1e7), log(8))
  } else {
    starts <- rbind(
      c(2.2, log(4), -0.10, -0.10, log_mid, log(0.7)),
      c(2.5, log(3.5), -0.15, 0, log(100), log(1)),
      c(2.0, log(5), 0, -0.20, log(30), log(0.5))
    )
    lower <- c(1, log(0.01), -1.5, -1.5, log(0.01), log(0.03))
    upper <- c(7, log(8), 1.5, 1.5, log(1e7), log(8))
  }
  set.seed(seed)
  if (n_starts > nrow(starts)) {
    extra <- starts[sample(seq_len(nrow(starts)), n_starts - nrow(starts), replace = TRUE), , drop = FALSE]
    extra <- extra + matrix(stats::rnorm(length(extra), 0, 0.15), nrow = nrow(extra))
    starts <- rbind(starts, extra)
  }
  starts <- starts[seq_len(min(n_starts, nrow(starts))), , drop = FALSE]
  fits <- lapply(seq_len(nrow(starts)), function(i) {
    try(stats::optim(starts[i, ], bounded_objective, data = d, reduced = reduced,
      method = "L-BFGS-B", lower = lower, upper = upper,
      control = list(maxit = 3000, factr = 1e7)), silent = TRUE)
  })
  ok <- vapply(fits, function(x) !inherits(x, "try-error") && is.finite(x$value), logical(1))
  if (!any(ok)) stop("All bounded-model optimisations failed")
  best <- fits[[which(ok)[which.min(vapply(fits[ok], `[[`, numeric(1), "value"))]]]

  # Refine with explicit physiological inequality constraints. Numerical
  # derivatives are stable here because there are only five/six parameters.
  constrained <- nloptr::nloptr(
    x0 = best$par,
    eval_f = function(x) bounded_loss(x, d, reduced),
    eval_grad_f = function(x) numDeriv::grad(
      function(y) bounded_loss(y, d, reduced), x),
    eval_g_ineq = function(x) bounded_constraints(x, d, reduced),
    eval_jac_g_ineq = function(x) numDeriv::jacobian(
      function(y) bounded_constraints(y, d, reduced), x),
    lb = lower, ub = upper,
    opts = list(algorithm = "NLOPT_LD_SLSQP", xtol_rel = 1e-8,
                maxeval = 2000L, print_level = 0L)
  )
  feasible <- max(bounded_constraints(constrained$solution, d, reduced)) <= 1e-7
  converged <- constrained$status %in% 1:4 && feasible
  if (!converged) stop(sprintf("Constrained optimisation failed: %s", constrained$message))
  theta <- constrained$solution
  coef <- if (reduced) c(
    D_bright_30 = theta[1], A_30 = exp(theta[2]), beta_age = theta[3],
    E50 = exp(theta[4]), gamma = exp(theta[5])
  ) else c(
    D_bright_30 = theta[1], A_30 = exp(theta[2]), beta_bright = theta[3],
    beta_A = theta[4], E50 = exp(theta[5]), gamma = exp(theta[6])
  )
  structure(list(coefficients = coef, convergence = 0L,
                 optimizer_status = constrained$status,
                 optimizer_message = constrained$message,
                 maximum_constraint = max(bounded_constraints(theta, d, reduced)),
                 objective = constrained$objective, reduced = reduced, n = nrow(d)),
            class = "bounded_pupil_fit")
}

fit_candidate_model <- function(model, data, seed = 20260731L, n_starts = 4L) {
  if (model == "bounded_full") return(fit_bounded_model(data, FALSE, n_starts, seed))
  if (model == "bounded_reduced") return(fit_bounded_model(data, TRUE, n_starts, seed))
  if (model == "log_linear") {
    return(stats::lm(pupil_diameter_mm ~ log10(m_edi_lux) * I((age_years - 30) / 10),
      data = data, weights = participant_weight))
  }
  if (model == "gam") {
    return(mgcv::gam(
      pupil_diameter_mm ~ s(log10(m_edi_lux), k = 5) + s(age_years, k = 5) +
        ti(log10(m_edi_lux), age_years, k = c(4, 4)),
      data = data, weights = participant_weight, method = "REML"
    ))
  }
  if (model == "age_only") {
    return(stats::lm(pupil_diameter_mm ~ I((age_years - 30) / 10),
                     data = data, weights = participant_weight))
  }
  if (model == "intercept_only") {
    return(stats::lm(pupil_diameter_mm ~ 1, data = data,
                     weights = participant_weight))
  }
  if (model == "watson_scenario") return(structure(list(), class = "watson_scenario_fit"))
  stop(sprintf("Unknown candidate model: %s", model))
}

predict_candidate_model <- function(fit, model, newdata,
                                    watson_field_diameter_deg = 60) {
  if (model == "bounded_full") {
    return(predict_bounded_melanopic(newdata$m_edi_lux, newdata$age_years,
                                     fit$coefficients))
  }
  if (model == "bounded_reduced") {
    return(predict_bounded_reduced(newdata$m_edi_lux, newdata$age_years,
                                   fit$coefficients))
  }
  if (model %in% c("log_linear", "gam", "age_only", "intercept_only")) {
    return(as.numeric(stats::predict(fit, newdata = newdata)))
  }
  if (model == "watson_scenario") {
    out <- rep(NA_real_, nrow(newdata))
    within_domain <- is.finite(newdata$photopic_illuminance_lux) &
      newdata$photopic_illuminance_lux >= 0 &
      is.finite(newdata$age_years) & newdata$age_years >= 1 & newdata$age_years <= 83
    out[within_domain] <- predict_watson_uniform_field(
      newdata$photopic_illuminance_lux[within_domain],
      field_diameter_deg = watson_field_diameter_deg,
      age = newdata$age_years[within_domain], eyes = "binocular",
      formula = "unified_mathematica"
    )
    return(out)
  }
  stop(sprintf("Unknown candidate model: %s", model))
}
