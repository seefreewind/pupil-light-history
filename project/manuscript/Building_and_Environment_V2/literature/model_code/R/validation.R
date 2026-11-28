# Participant-grouped validation and performance summaries ----------------

make_grouped_folds <- function(data, k = 10L, repeats = 10L,
                               seed = 20260804L) {
  participants <- unique(data[c("participant_id", "age_years")])
  participants <- participants[order(participants$age_years, participants$participant_id), ]
  q <- unique(stats::quantile(participants$age_years, probs = seq(0, 1, length.out = 5),
                              type = 2))
  participants$stratum <- cut(participants$age_years, breaks = q,
                              include.lowest = TRUE, labels = FALSE)
  assignments <- vector("list", repeats)
  for (r in seq_len(repeats)) {
    set.seed(seed + r - 1L)
    fold <- integer(nrow(participants))
    for (s in unique(participants$stratum)) {
      idx <- which(participants$stratum == s)
      idx <- sample(idx)
      offset <- sample.int(k, 1L) - 1L
      fold[idx] <- ((seq_along(idx) - 1L + offset) %% k) + 1L
    }
    assignments[[r]] <- data.frame(
      repetition = r, participant_id = participants$participant_id,
      age_years = participants$age_years, age_stratum = participants$stratum,
      fold = fold, stringsAsFactors = FALSE
    )
  }
  do.call(rbind, assignments)
}

run_grouped_cross_validation <- function(data, folds,
    models = c("bounded_full", "bounded_reduced", "log_linear", "gam",
               "watson_scenario", "age_only", "intercept_only"),
    seed = 20260804L) {
  jobs <- unique(folds[c("repetition", "fold")])
  output <- vector("list", nrow(jobs) * length(models))
  at <- 0L
  for (j in seq_len(nrow(jobs))) {
    r <- jobs$repetition[j]
    f <- jobs$fold[j]
    test_ids <- folds$participant_id[folds$repetition == r & folds$fold == f]
    train <- data[!data$participant_id %in% test_ids, , drop = FALSE]
    test <- data[data$participant_id %in% test_ids, , drop = FALSE]
    for (m in models) {
      at <- at + 1L
      error <- NA_character_
      pred <- try({
        fit <- fit_candidate_model(m, train, seed = seed + r * 100L + f)
        predict_candidate_model(fit, m, test)
      }, silent = TRUE)
      if (inherits(pred, "try-error")) {
        error <- as.character(pred)
        pred <- rep(NA_real_, nrow(test))
      }
      output[[at]] <- data.frame(
        repetition = r, fold = f, model = m,
        participant_id = test$participant_id, age_years = test$age_years,
        light_bin = test$light_bin, m_edi_lux = test$m_edi_lux,
        observed_mm = test$pupil_diameter_mm, predicted_mm = pred,
        fit_error = error, stringsAsFactors = FALSE
      )
    }
  }
  do.call(rbind, output)
}

metric_row <- function(x) {
  ok <- is.finite(x$observed_mm) & is.finite(x$predicted_mm)
  x <- x[ok, , drop = FALSE]
  residual <- x$observed_mm - x$predicted_mm
  per_id_rmse <- tapply(residual^2, x$participant_id, function(v) sqrt(mean(v)))
  per_id_mae <- tapply(abs(residual), x$participant_id, mean)
  calibration <- if (nrow(x) > 2 && stats::sd(x$predicted_mm) > 0) {
    stats::coef(stats::lm(observed_mm ~ predicted_mm, data = x))
  } else c(NA_real_, NA_real_)
  data.frame(
    n_predictions = nrow(x),
    rmse = sqrt(mean(residual^2)), mae = mean(abs(residual)),
    participant_balanced_rmse = mean(per_id_rmse),
    participant_balanced_mae = mean(per_id_mae),
    calibration_intercept = calibration[1], calibration_slope = calibration[2],
    proportion_outside_1_9_mm = mean(x$predicted_mm < 1 | x$predicted_mm > 9)
  )
}

summarise_cv_performance <- function(predictions) {
  split_model <- split(predictions, predictions$model)
  out <- do.call(rbind, lapply(names(split_model), function(m) {
    cbind(model = m, metric_row(split_model[[m]]), stringsAsFactors = FALSE)
  }))
  rownames(out) <- NULL
  out[order(out$participant_balanced_rmse), ]
}

summarise_cv_subgroups <- function(predictions) {
  predictions$age_group <- cut(predictions$age_years,
    breaks = c(-Inf, 29, 44, 59, Inf), labels = c("18-29", "30-44", "45-59", "60+"))
  predictions$illumination_decade <- cut(predictions$m_edi_lux,
    breaks = c(1, 10, 100, 1000, 10000, Inf), right = FALSE)
  keys <- interaction(predictions$model, predictions$age_group,
                      predictions$illumination_decade, drop = TRUE)
  out <- lapply(split(predictions, keys), function(x) {
    residual <- x$observed_mm - x$predicted_mm
    data.frame(model = x$model[1], age_group = as.character(x$age_group[1]),
      illumination_decade = as.character(x$illumination_decade[1]),
      n = sum(is.finite(residual)), rmse = sqrt(mean(residual^2, na.rm = TRUE)),
      mae = mean(abs(residual), na.rm = TRUE))
  })
  do.call(rbind, out)
}

paired_participant_comparisons <- function(predictions, reference = "bounded_full",
                                           seed = 20260804L, n_boot = 2000L) {
  residual <- predictions$observed_mm - predictions$predicted_mm
  participant_rmse <- aggregate(residual^2,
    predictions[c("model", "participant_id")], mean, na.rm = TRUE)
  participant_rmse$rmse <- sqrt(participant_rmse$x)
  wide <- reshape(participant_rmse[c("participant_id", "model", "rmse")],
                  idvar = "participant_id", timevar = "model", direction = "wide")
  ref_col <- paste0("rmse.", reference)
  comparators <- setdiff(names(wide)[grepl("^rmse[.]", names(wide))], ref_col)
  set.seed(seed)
  rows <- lapply(comparators, function(col) {
    delta <- wide[[col]] - wide[[ref_col]]
    delta <- delta[is.finite(delta)]
    boot <- replicate(n_boot, mean(sample(delta, replace = TRUE)))
    data.frame(reference = reference, comparator = sub("^rmse[.]", "", col),
      mean_rmse_advantage_mm = mean(delta),
      lower_95 = unname(stats::quantile(boot, 0.025)),
      upper_95 = unname(stats::quantile(boot, 0.975)), n_participants = length(delta))
  })
  do.call(rbind, rows)
}

watson_scenario_diameters <- function() {
  sort(unique(c(
    round(exp(seq(log(0.4), log(120), length.out = 41)), 8),
    0.4, 10, 25.4, 60, 120
  )))
}

compare_watson_uniform_field_scenarios <- function(
    cv_predictions, summary_data,
    field_diameters_deg = watson_scenario_diameters(),
    seed = 20260804L, n_boot = 2000L) {
  bounded <- cv_predictions[cv_predictions$model == "bounded_full", , drop = FALSE]
  bounded <- stats::aggregate(
    predicted_mm ~ participant_id + light_bin + age_years + m_edi_lux + observed_mm,
    bounded, mean, na.rm = TRUE
  )
  names(bounded)[names(bounded) == "predicted_mm"] <- "bounded_predicted_mm"
  summary_key <- paste(summary_data$participant_id, summary_data$light_bin)
  bounded_key <- paste(bounded$participant_id, bounded$light_bin)
  bounded$photopic_illuminance_lux <- summary_data$photopic_illuminance_lux[
    match(bounded_key, summary_key)
  ]
  bounded <- bounded[
    is.finite(bounded$bounded_predicted_mm) &
      is.finite(bounded$observed_mm) &
      is.finite(bounded$photopic_illuminance_lux) &
      bounded$photopic_illuminance_lux >= 0 &
      is.finite(bounded$age_years) &
      bounded$age_years >= 1 & bounded$age_years <= 83,
    , drop = FALSE
  ]

  prediction_rows <- vector("list", length(field_diameters_deg))
  comparison_rows <- vector("list", length(field_diameters_deg))
  for (i in seq_along(field_diameters_deg)) {
    diameter <- field_diameters_deg[i]
    watson <- predict_watson_uniform_field(
      bounded$photopic_illuminance_lux, diameter, bounded$age_years,
      eyes = "binocular", formula = "unified_mathematica"
    )
    prediction_difference <- watson - bounded$bounded_predicted_mm
    bounded_residual <- bounded$observed_mm - bounded$bounded_predicted_mm
    watson_residual <- bounded$observed_mm - watson
    bounded_participant_rmse <- tapply(
      bounded_residual^2, bounded$participant_id, function(x) sqrt(mean(x))
    )
    watson_participant_rmse <- tapply(
      watson_residual^2, bounded$participant_id, function(x) sqrt(mean(x))
    )
    bounded_participant_mae <- tapply(
      abs(bounded_residual), bounded$participant_id, mean
    )
    watson_participant_mae <- tapply(
      abs(watson_residual), bounded$participant_id, mean
    )
    common_ids <- intersect(names(bounded_participant_rmse),
                            names(watson_participant_rmse))
    paired_rmse_difference <- watson_participant_rmse[common_ids] -
      bounded_participant_rmse[common_ids]
    set.seed(seed + i - 1L)
    bootstrap_difference <- replicate(
      n_boot,
      mean(sample(paired_rmse_difference, replace = TRUE))
    )
    calibration <- stats::coef(stats::lm(bounded$observed_mm ~ watson))
    difference_quantiles <- stats::quantile(
      prediction_difference, c(0.025, 0.5, 0.975), na.rm = TRUE
    )
    comparison_rows[[i]] <- data.frame(
      field_diameter_deg = diameter,
      field_evidence = ifelse(
        diameter >= 0.4 && diameter <= 25.4,
        "Stanley-Davies source range", "Extrapolative field scenario"
      ),
      n_predictions = length(watson),
      n_participants = length(common_ids),
      bounded_participant_balanced_rmse = mean(bounded_participant_rmse[common_ids]),
      watson_participant_balanced_rmse = mean(watson_participant_rmse[common_ids]),
      bounded_participant_balanced_mae = mean(bounded_participant_mae[common_ids]),
      watson_participant_balanced_mae = mean(watson_participant_mae[common_ids]),
      paired_mean_rmse_difference_mm = mean(paired_rmse_difference),
      paired_rmse_difference_lower_95 = unname(stats::quantile(
        bootstrap_difference, 0.025
      )),
      paired_rmse_difference_upper_95 = unname(stats::quantile(
        bootstrap_difference, 0.975
      )),
      watson_row_rmse = sqrt(mean(watson_residual^2)),
      watson_row_mae = mean(abs(watson_residual)),
      watson_calibration_intercept = unname(calibration[1]),
      watson_calibration_slope = unname(calibration[2]),
      prediction_correlation = stats::cor(
        bounded$bounded_predicted_mm, watson
      ),
      mean_prediction_difference_mm = mean(prediction_difference),
      prediction_difference_q025_mm = unname(difference_quantiles[1]),
      median_prediction_difference_mm = unname(difference_quantiles[2]),
      prediction_difference_q975_mm = unname(difference_quantiles[3])
    )
    prediction_rows[[i]] <- data.frame(
      bounded[c(
        "participant_id", "light_bin", "age_years", "m_edi_lux",
        "photopic_illuminance_lux", "observed_mm", "bounded_predicted_mm"
      )],
      field_diameter_deg = diameter,
      watson_predicted_mm = watson,
      prediction_difference_mm = prediction_difference
    )
  }
  list(
    comparison = do.call(rbind, comparison_rows),
    predictions = do.call(rbind, prediction_rows)
  )
}
# Residual temporal dependence ---------------------------------------------

summarise_residual_autocorrelation <- function(data, coefficients,
                                                maximum_lag = 20L,
                                                minimum_pairs = 10L) {
  required <- c("participant_id", "sample_number", "m_edi_lux",
                "age_years", "pupil_diameter_mm")
  if (!all(required %in% names(data))) {
    stop("Residual autocorrelation data are missing required columns")
  }
  x <- data[stats::complete.cases(data[required]), required, drop = FALSE]
  x$predicted_mm <- predict_bounded_melanopic(
    x$m_edi_lux, x$age_years, coefficients
  )
  x$residual_mm <- x$pupil_diameter_mm - x$predicted_mm
  by_participant <- split(x, x$participant_id)

  rows <- lapply(seq_len(maximum_lag), function(lag) {
    participant_correlations <- vapply(by_participant, function(d) {
      d <- d[order(d$sample_number), , drop = FALSE]
      if (nrow(d) <= lag) return(NA_real_)
      left <- seq_len(nrow(d) - lag)
      right <- left + lag
      adjacent <- (d$sample_number[right] - d$sample_number[left]) == lag
      if (sum(adjacent) < minimum_pairs) return(NA_real_)
      stats::cor(d$residual_mm[left[adjacent]],
                 d$residual_mm[right[adjacent]], use = "complete.obs")
    }, numeric(1))
    participant_correlations <- participant_correlations[
      is.finite(participant_correlations)
    ]
    data.frame(
      lag_samples = lag,
      median_autocorrelation = stats::median(participant_correlations),
      lower_quartile = unname(stats::quantile(participant_correlations, 0.25)),
      upper_quartile = unname(stats::quantile(participant_correlations, 0.75)),
      n_participants = length(participant_correlations)
    )
  })
  do.call(rbind, rows)
}
